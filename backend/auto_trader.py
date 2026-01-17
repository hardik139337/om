import time
import threading
import json
import random
import re
from datetime import datetime
from portfolio import Portfolio

# Try imports
try:
    from crewai import Crew, Process
    from agents import trading_agents
    from tasks import trading_tasks
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False
    print("WARNING: CrewAI not imported in auto_trader")

class AutoTrader:
    def __init__(self):
        self.running = False
        self.thread = None
        self.portfolio = Portfolio()
        self.watched_symbols = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "TATAMOTORS"]
        # Base prices for simulation
        self.prices = {
            "RELIANCE": 2500.0,
            "TCS": 3500.0,
            "INFY": 1500.0,
            "HDFCBANK": 1600.0,
            "TATAMOTORS": 600.0
        }

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run_loop, daemon=True)
            self.thread.start()
            return True, "Auto-trading started."
        return False, "Already running."

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        return True, "Auto-trading stopped."

    def get_status(self):
        return {
            "running": self.running,
            "portfolio": self.portfolio.get_status(current_prices=self.prices)
        }

    def _get_current_price(self, symbol):
        # Simulate market fluctuation
        base = self.prices.get(symbol, 1000.0)
        fluctuation = random.uniform(-0.02, 0.02) # +/- 2%
        new_price = base * (1 + fluctuation)
        self.prices[symbol] = new_price # Update "market" price
        return new_price

    def _run_loop(self):
        print("Auto-Trader Loop Started")
        while self.running:
            try:
                # 1. Update Prices
                for sym in self.watched_symbols:
                    self._get_current_price(sym)

                # 2. Check Stop Loss FIRST
                sells_needed = self.portfolio.check_stop_loss(self.prices)
                if sells_needed:
                    for sym, qty, reason in sells_needed:
                        price = self.prices[sym]
                        success, msg = self.portfolio.execute_trade("SELL", sym, price, qty, reason)
                        print(f"STOP LOSS EXECUTED: {msg}")

                    # If we executed stop loss, skip analysis for this cycle to let dust settle
                    time.sleep(5)
                    continue

                # 3. Check profit target
                status = self.portfolio.get_status(self.prices)
                if status["total_profit"] >= 1000000:
                    print("TARGET REACHED! Stopping trading.")
                    self.running = False
                    break

                # 4. Pick a random symbol to analyze for new trades
                symbol = random.choice(self.watched_symbols)
                price = self.prices[symbol]
                print(f"Analyzing {symbol} at {price:.2f}...")

                decision = self._analyze_stock(symbol)
                
                if decision:
                    action = decision.get("action", "HOLD").upper()
                    qty = int(decision.get("quantity", 0))
                    reason = decision.get("reason", "No reason provided")
                    
                    if action == "BUY" and qty > 0:
                        success, msg = self.portfolio.execute_trade("BUY", symbol, price, qty, reason)
                        print(f"Executed BUY: {msg}")
                        if not success:
                             print(f"BUY Failed: {msg}")
                    elif action == "SELL" and qty > 0:
                        success, msg = self.portfolio.execute_trade("SELL", symbol, price, qty, reason)
                        print(f"Executed SELL: {msg}")
                    else:
                        print(f"Decision: {action} (Qty: {qty}) - {reason}")

                # Sleep interval
                time.sleep(10) 
                
            except Exception as e:
                print(f"Error in trading loop: {e}")
                time.sleep(5)

    def _analyze_stock(self, symbol):
        if not CREWAI_AVAILABLE:
            # Mock analysis
            actions = ["BUY", "SELL", "HOLD"]
            return {
                "action": random.choice(actions),
                "quantity": random.randint(1, 10),
                "confidence": 0.5,
                "reason": "Mock random decision (CrewAI missing)"
            }

        try:
            agents = trading_agents()
            tasks = trading_tasks()
            
            researcher = agents.news_researcher()
            analyst = agents.market_analyst()
            trader = agents.trader()
            
            research_task = tasks.research_news(researcher, symbol)
            analysis_task = tasks.analyze_sentiment(analyst, symbol)
            trade_task = tasks.recommend_trade(trader, symbol)
            
            crew = Crew(
                agents=[researcher, analyst, trader],
                tasks=[research_task, analysis_task, trade_task],
                verbose=False, # Reduce logs
                process=Process.sequential
            )
            
            result_str = str(crew.kickoff())
            
            # Extract JSON from result
            # Look for JSON structure in the output string
            json_match = re.search(r'\{.*\}', result_str, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                return json.loads(json_str)
            else:
                print(f"Could not parse JSON from Crew output: {result_str}")
                return None
                
        except Exception as e:
            print(f"CrewAI Execution Error: {e}")
            return None
