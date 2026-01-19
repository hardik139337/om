import json
import os
from datetime import datetime

PORTFOLIO_FILE = "portfolio.json"
TARGET_PROFIT = 1000000.0  # ₹10 Lakhs

class Portfolio:
    def __init__(self, starting_balance=100000.0, max_position_percent=0.20, max_drawdown_percent=0.15):
        # Default starting balance 1 Lakh if not specified in file
        self.starting_balance = starting_balance
        self.max_position_percent = max_position_percent
        self.max_drawdown_percent = max_drawdown_percent
        self.file_path = PORTFOLIO_FILE
        self.data = self._load_portfolio()
        
        # Ensure starting_balance in data matches configuration or initial load
        if "starting_balance" not in self.data:
            self.data["starting_balance"] = self.starting_balance

    def _load_portfolio(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                pass
        
        return {
            "balance": self.starting_balance,
            "positions": {},  # symbol: {"qty": 0, "avg_price": 0.0, "stop_loss": 0.0}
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
        starting_bal = self.data.get("starting_balance", self.starting_balance)
        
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

        total_net_profit = realized_profit + unrealized_profit
        
        # Check Drawdown (Based on Peak Equity vs Current Equity is standard, but here relative to starting for simplicity/safety)
        # Or relative to High Water Mark? Let's use simple Drawdown from Starting Balance for "Capital Preservation"
        drawdown_hit = False
        if total_net_profit < -(starting_bal * self.max_drawdown_percent):
            drawdown_hit = True

        target_reached = False
        if realized_profit >= TARGET_PROFIT:
             target_reached = True

        return {
            "balance": balance,
            "total_value": total_value,
            "realized_profit": realized_profit,
            "unrealized_profit": unrealized_profit,
            "total_profit": total_net_profit,
            "positions": portfolio_details,
            "trade_history": self.data["trade_history"],
            "target_reached": target_reached,
            "drawdown_hit": drawdown_hit,
            "target_amount": TARGET_PROFIT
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
                # If price drops below Stop Loss (for Long positions)
                if stop_loss > 0 and price <= stop_loss:
                    triggered.append((symbol, info["qty"], price, f"STOP LOSS TRIGGERED at {price} (SL: {stop_loss})"))
        return triggered

    def check_risk(self, action, symbol, price, quantity, total_portfolio_value, stop_loss=0.0):
        """
        Returns (True, "") if risk check passes, or (False, "Reason") if it fails.
        """
        if action == "BUY":
            # 0. Check Global Constraints
            status = self.get_status()
            if status["target_reached"]:
                return False, "Target Profit Reached. Trading Halted."
            if status["drawdown_hit"]:
                return False, "Max Drawdown Hit. Trading Halted."

            cost = price * quantity
            
            # 1. Max Position Limit (Portfolio Concentration Risk)
            current_pos_qty = self.data["positions"].get(symbol, {}).get("qty", 0)
            new_pos_value = ((current_pos_qty + quantity) * price)
            
            if new_pos_value > (total_portfolio_value * self.max_position_percent):
                return False, f"Risk Alert: Position size would exceed {self.max_position_percent*100}% limit."

            # 2. Risk Per Trade (Capital at Risk)
            # If stop loss is provided, check if potential loss exceeds 1-2% of capital
            if stop_loss > 0:
                risk_per_share = price - stop_loss
                if risk_per_share < 0:
                     return False, f"Invalid Stop Loss: {stop_loss} > Entry {price}"
                     
                total_risk_amount = risk_per_share * quantity
                # 1.5% Risk Rule
                max_risk_amount = total_portfolio_value * 0.015 
                
                if total_risk_amount > max_risk_amount:
                    return False, f"Risk Alert: Trade risk ({total_risk_amount:.2f}) exceeds 1.5% limit ({max_risk_amount:.2f})"

        return True, ""

    def execute_trade(self, action, symbol, price, quantity, reason="", stop_loss=0.0):
        if quantity <= 0:
            return False, "Quantity must be positive"

        # Calculate total portfolio value for risk check
        # We need current value, so we sum cash + current positions (valued at avg price for now as approx)
        current_value = self.data["balance"]
        for s, p in self.data["positions"].items():
            # Ideally use current market price, but inside execute_trade we might only have one symbol's price
            # We use avg_price as a proxy for 'invested capital' or use the passed price if it matches symbol
            curr_p = price if s == symbol else p["avg_price"] 
            current_value += p["qty"] * curr_p
            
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
                if (curr_qty + quantity) > 0:
                    new_avg = ((curr_qty * curr_avg) + cost) / (curr_qty + quantity)
                else:
                    new_avg = price

                self.data["positions"][symbol]["qty"] += quantity
                self.data["positions"][symbol]["avg_price"] = new_avg
                
                # Update stop loss if provided. If strictly averaging down, we might want to adjust SL, 
                # but for this system, we take the new SL if provided, or keep old one.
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
                return True, f"Sold {quantity} {symbol} at {price}. Profit: {profit:.2f}"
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