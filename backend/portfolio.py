import json
import os
from datetime import datetime

PORTFOLIO_FILE = "portfolio.json"

class Portfolio:
    def __init__(self, starting_balance=1000000.0, max_position_percent=0.20, max_drawdown_percent=0.15):
        self.starting_balance = starting_balance
        self.max_position_percent = max_position_percent
        self.max_drawdown_percent = max_drawdown_percent
        self.file_path = PORTFOLIO_FILE
        self.data = self._load_portfolio()

    def _load_portfolio(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                pass
        
        return {
            "balance": self.starting_balance,
            "positions": {},  # symbol: {"qty": 0, "avg_price": 0.0}
            "trade_history": [],
            "realized_profit": 0.0,
            "starting_balance": self.starting_balance
        }

    def _save_portfolio(self):
        with open(self.file_path, 'w') as f:
            json.dump(self.data, f, indent=4)

    def get_status(self, current_prices=None):
        """
        Returns current portfolio status.
        If current_prices (dict of symbol: price) is provided, calculates unrealized profit.
        """
        balance = self.data["balance"]
        positions = self.data["positions"]
        realized_profit = self.data["realized_profit"]
        
        total_value = balance
        unrealized_profit = 0.0
        
        portfolio_details = []

        for symbol, info in positions.items():
            qty = info["qty"]
            avg_price = info["avg_price"]
            stop_loss = info.get("stop_loss", 0.0)
            
            current_price = current_prices.get(symbol, avg_price) if current_prices else avg_price
            
            position_value = qty * current_price
            total_value += position_value
            
            pnl = (current_price - avg_price) * qty
            unrealized_profit += pnl
            
            portfolio_details.append({
                "symbol": symbol,
                "qty": qty,
                "avg_price": avg_price,
                "current_price": current_price,
                "stop_loss": stop_loss,
                "value": position_value,
                "pnl": pnl
            })

        total_profit = (total_value - self.data["starting_balance"])
        
        # Check Drawdown
        drawdown_hit = False
        if total_profit < -(self.data["starting_balance"] * self.max_drawdown_percent):
            drawdown_hit = True

        return {
            "balance": balance,
            "total_value": total_value,
            "realized_profit": realized_profit,
            "unrealized_profit": unrealized_profit,
            "total_profit": total_profit,
            "positions": portfolio_details,
            "trade_history": self.data["trade_history"],
            "target_reached": total_profit >= 1000000,
            "drawdown_hit": drawdown_hit
        }

    def check_stop_losses(self, current_prices):
        """
        Checks if any position has hit its stop loss.
        Returns a list of tuples (symbol, quantity, current_price, reason) to be sold.
        """
        triggered = []
        for symbol, info in self.data["positions"].items():
            if symbol in current_prices:
                price = current_prices[symbol]
                stop_loss = info.get("stop_loss", 0.0)
                if stop_loss > 0 and price <= stop_loss:
                    triggered.append((symbol, info["qty"], price, f"STOP LOSS TRIGGERED at {price}"))
        return triggered

    def check_risk(self, action, symbol, price, quantity, total_portfolio_value, stop_loss=0.0):
        """
        Returns (True, "") if risk check passes, or (False, "Reason") if it fails.
        """
        if action == "BUY":
            cost = price * quantity
            # 1. Max Position Limit
            current_pos_qty = self.data["positions"].get(symbol, {}).get("qty", 0)
            new_pos_value = ((current_pos_qty + quantity) * price)
            
            if new_pos_value > (total_portfolio_value * self.max_position_percent):
                return False, f"Risk Alert: Position size would exceed {self.max_position_percent*100}% limit."

            # 2. Risk Per Trade (Optional but good)
            # If stop loss is provided, check if loss exceeds X% of capital
            if stop_loss > 0:
                risk_per_share = price - stop_loss
                total_risk = risk_per_share * quantity
                max_risk = total_portfolio_value * 0.02 # Max 2% risk per trade
                if total_risk > max_risk:
                    return False, f"Risk Alert: Trade risk ({total_risk:.2f}) exceeds 2% limit ({max_risk:.2f})"

        return True, ""

    def execute_trade(self, action, symbol, price, quantity, reason="", stop_loss=0.0):
        if quantity <= 0:
            return False, "Quantity must be positive"

        # Calculate total portfolio value for risk check
        current_value = self.data["balance"]
        for s, p in self.data["positions"].items():
            current_value += p["qty"] * p["avg_price"]
            
        # Risk Check
        passed, risk_msg = self.check_risk(action, symbol, price, quantity, current_value, stop_loss)
        if not passed:
            return False, risk_msg

        cost = price * quantity
        
        if action == "BUY":
            if self.data["balance"] >= cost:
                self.data["balance"] -= cost
                
                # Update position
                if symbol not in self.data["positions"]:
                    self.data["positions"][symbol] = {"qty": 0, "avg_price": 0.0, "stop_loss": 0.0}
                
                curr_qty = self.data["positions"][symbol]["qty"]
                curr_avg = self.data["positions"][symbol]["avg_price"]
                
                # Weighted average price
                new_avg = ((curr_qty * curr_avg) + cost) / (curr_qty + quantity)
                
                self.data["positions"][symbol]["qty"] += quantity
                self.data["positions"][symbol]["avg_price"] = new_avg
                # Update stop loss only if provided (or keep existing if stricter? For now, overwrite if provided)
                if stop_loss > 0:
                    self.data["positions"][symbol]["stop_loss"] = stop_loss
                
                self._record_trade("BUY", symbol, price, quantity, reason)
                self._save_portfolio()
                return True, f"Bought {quantity} {symbol} at {price} (SL: {stop_loss})"
            else:
                return False, "Insufficient funds"

        elif action == "SELL":
            if symbol in self.data["positions"] and self.data["positions"][symbol]["qty"] >= quantity:
                self.data["balance"] += cost
                
                avg_price = self.data["positions"][symbol]["avg_price"]
                profit = (price - avg_price) * quantity
                self.data["realized_profit"] += profit
                
                self.data["positions"][symbol]["qty"] -= quantity
                
                # Clean up empty positions
                if self.data["positions"][symbol]["qty"] == 0:
                    del self.data["positions"][symbol]
                
                self._record_trade("SELL", symbol, price, quantity, reason)
                self._save_portfolio()
                return True, f"Sold {quantity} {symbol} at {price}. Profit: {profit}"
            else:
                return False, "Insufficient position"
        
        return False, "Invalid action"

    def _record_trade(self, action, symbol, price, quantity, reason):
        trade = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "symbol": symbol,
            "price": price,
            "qty": quantity,
            "reason": reason
        }
        self.data["trade_history"].append(trade)
