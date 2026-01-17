import json
import os
from datetime import datetime

PORTFOLIO_FILE = "portfolio.json"

class Portfolio:
    MAX_POSITION_PCT = 0.20  # Max 20% of portfolio value in one stock
    STOP_LOSS_PCT = 0.05     # Sell if price drops 5% below avg_price

    def __init__(self, starting_balance=1000000.0):
        self.starting_balance = starting_balance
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
                "value": position_value,
                "pnl": pnl
            })

        total_profit = (total_value - self.data["starting_balance"])
        
        return {
            "balance": balance,
            "total_value": total_value,
            "realized_profit": realized_profit,
            "unrealized_profit": unrealized_profit,
            "total_profit": total_profit,
            "positions": portfolio_details,
            "trade_history": self.data["trade_history"],
            "target_reached": total_profit >= 1000000
        }

    def execute_trade(self, action, symbol, price, quantity, reason=""):
        if quantity <= 0:
            return False, "Quantity must be positive"

        cost = price * quantity
        
        # Calculate current total value for risk checks
        status = self.get_status({symbol: price}) # Estimate current value
        total_value = status["total_value"]

        if action == "BUY":
            # Risk Check: Max Position Size
            current_position_value = 0
            if symbol in self.data["positions"]:
                current_position_value = self.data["positions"][symbol]["qty"] * price

            projected_position_value = current_position_value + cost

            if projected_position_value > (total_value * self.MAX_POSITION_PCT):
                 return False, f"Risk Check Failed: Position exceeds {self.MAX_POSITION_PCT*100}% of portfolio"

            if self.data["balance"] >= cost:
                self.data["balance"] -= cost
                
                # Update position
                if symbol not in self.data["positions"]:
                    self.data["positions"][symbol] = {"qty": 0, "avg_price": 0.0}
                
                curr_qty = self.data["positions"][symbol]["qty"]
                curr_avg = self.data["positions"][symbol]["avg_price"]
                
                # Weighted average price
                new_avg = ((curr_qty * curr_avg) + cost) / (curr_qty + quantity)
                
                self.data["positions"][symbol]["qty"] += quantity
                self.data["positions"][symbol]["avg_price"] = new_avg
                
                self._record_trade("BUY", symbol, price, quantity, reason)
                self._save_portfolio()
                return True, f"Bought {quantity} {symbol} at {price}"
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

    def check_stop_loss(self, current_prices):
        """
        Checks all positions against current prices.
        Returns a list of (symbol, quantity, reason) to sell.
        """
        sells_needed = []
        for symbol, info in self.data["positions"].items():
            avg_price = info["avg_price"]
            current_price = current_prices.get(symbol)

            if current_price:
                pct_change = (current_price - avg_price) / avg_price
                if pct_change <= -self.STOP_LOSS_PCT:
                    reason = f"STOP LOSS TRIGGERED: Dropped {pct_change*100:.2f}% (Limit: -{self.STOP_LOSS_PCT*100}%)"
                    sells_needed.append((symbol, info["qty"], reason))

        return sells_needed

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
