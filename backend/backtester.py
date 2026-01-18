import random
import time
from portfolio import Portfolio

class Backtester:
    def __init__(self, initial_balance=1000000.0):
        self.portfolio = Portfolio(starting_balance=initial_balance)
        self.symbols = ["RELIANCE", "TCS", "INFY", "HDFCBANK"]
        self.history = {} # Stores price history for plotting/analysis if needed
        self.current_prices = {}
        
        # Initialize starting prices
        self.prices = {
            "RELIANCE": 2500.0,
            "TCS": 3500.0,
            "INFY": 1500.0,
            "HDFCBANK": 1600.0
        }
        for s in self.symbols:
            self.history[s] = [self.prices[s]]

    def generate_price_movement(self, symbol, trend="neutral", volatility=0.02):
        """
        Simulates next price step based on trend and volatility.
        """
        current = self.prices[symbol]
        change = random.gauss(0, volatility) # Normal distribution
        
        if trend == "bull":
            change += 0.005 # Stronger upward drift
        elif trend == "bear":
            change -= 0.005 
        elif trend == "crash":
            change -= 0.05 # Heavy drop
            
        new_price = current * (1 + change)
        self.prices[symbol] = new_price
        self.history[symbol].append(new_price)
        return new_price

    def mock_agent_signal(self, symbol):
        """
        Simulates an Agent's decision. 
        """
        # Simple strategy: Buy if price is higher than 3 steps ago (Momentum)
        history = self.history[symbol]
        if len(history) < 4:
            return None
        
        current = history[-1]
        past = history[-4]
        
        change_pct = (current - past) / past
        # print(f"DEBUG: {symbol} Change: {change_pct:.4f}") # Too noisy for final output, kept off
        
        if current > past * 1.005: # 0.5% Up
            return {
                "action": "BUY", 
                "stop_loss": current * 0.95, # 5% wide SL to allow trade room
                "take_profit": current * 1.10
            }
        elif current < past * 0.995: # 0.5% Down
            return {"action": "SELL"}
            
        return {"action": "HOLD"}

    def run(self, steps=100, scenario="normal"):
        print(f"\n--- Starting Backtest: {scenario.upper()} ({steps} steps) ---")
        
        for i in range(steps):
            # 1. Update Market
            for symbol in self.symbols:
                trend = "neutral"
                if scenario == "bull_run":
                    trend = "bull"
                elif scenario == "market_crash" and i > steps * 0.7:
                    trend = "crash" 
                
                self.generate_price_movement(symbol, trend)
            
            # 2. Check Stop Losses
            triggered = self.portfolio.check_stop_losses(self.prices)
            for s, q, p, r in triggered:
                print(f"Step {i}: STOP LOSS TRIGGERED for {s} at {p:.2f}")
                self.portfolio.execute_trade("SELL", s, p, q, r)
            
            # 3. Simulate Trading
            symbol = random.choice(self.symbols)
            signal = self.mock_agent_signal(symbol)
            
            # Force trade at step 10 if empty to verify logic
            if i == 10 and len(self.portfolio.data["positions"]) == 0:
                print("Step 10: FORCING TEST TRADE on RELIANCE")
                signal = {"action": "BUY", "stop_loss": self.prices["RELIANCE"]*0.90, "take_profit": 0}
                symbol = "RELIANCE"

            if signal:
                action = signal["action"]
                price = self.prices[symbol]
                
                if action == "BUY":
                    stop_loss = signal.get("stop_loss", price * 0.95)
                    balance = self.portfolio.data["balance"]
                    risk_amount = balance * 0.02 
                    risk_per_share = price - stop_loss
                    
                    if risk_per_share > 0:
                        qty = int(risk_amount / risk_per_share)
                        if qty > 0:
                            success, msg = self.portfolio.execute_trade("BUY", symbol, price, qty, "Backtest Signal", stop_loss=stop_loss)
                            if success:
                                print(f"Step {i}: BUY {symbol} x{qty} @ {price:.2f} (SL: {stop_loss:.2f})")
                
                elif action == "SELL":
                    positions = self.portfolio.data["positions"]
                    if symbol in positions:
                        qty = positions[symbol]["qty"]
                        success, msg = self.portfolio.execute_trade("SELL", symbol, price, qty, "Backtest Signal")
                        if success:
                            print(f"Step {i}: SELL {symbol} x{qty} @ {price:.2f}")

            # Check Drawdown
            status = self.portfolio.get_status(self.prices)
            if status["drawdown_hit"]:
                print(f"!!! STOPPING BACKTEST at step {i}: Max Drawdown Hit !!!")
                break
                
            if i % (steps // 10) == 0:
                print(f"Step {i}: Balance={status['total_value']:.2f}, PnL={status['total_profit']:.2f}")

        self.print_report()

    def print_report(self):
        status = self.portfolio.get_status(self.prices)
        print("\n=== BACKTEST RESULTS ===")
        print(f"Final Portfolio Value: {status['total_value']:.2f}")
        print(f"Total Return: {status['total_profit']:.2f}")
        print(f"Return %: {(status['total_profit'] / 1000000 * 100):.2f}%")
        print(f"Trades Executed: {len(status['trade_history'])}")
        print(f"Open Positions: {len(status['positions'])}")
        print("========================\n")

if __name__ == "__main__":
    # Test 1: Bull Market
    bt1 = Backtester()
    bt1.run(steps=200, scenario="bull_run")
    
    # Test 2: Market Crash (Stress Test Risk Logic)
    bt2 = Backtester() # Reset
    bt2.run(steps=200, scenario="market_crash")
