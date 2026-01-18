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
except Exception:
    CREWAI_AVAILABLE = False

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
                # 1. Update prices and Check Status
                # Update all prices first to ensure accurate portfolio valuation
                for s in self.watched_symbols:
                    self._get_current_price(s)
                
                status = self.portfolio.get_status(self.prices)
                
                # Check Global Constraints
                if status["target_reached"]:
                    print("SUCCESS: Profit Target Reached! Stopping trading.")
                    self.running = False
                    break
                
                if status.get("drawdown_hit", False):
                    print("RISK ALERT: Max Drawdown Limit Hit! Stopping trading to preserve capital.")
                    self.running = False
                    break

                # 2. Check Stop Losses (Continuous Monitoring)
                triggered_stops = self.portfolio.check_stop_losses(self.prices)
                for symbol, qty, price, reason in triggered_stops:
                    print(f"EXECUTING STOP LOSS for {symbol}")
                    self.portfolio.execute_trade("SELL", symbol, price, qty, reason)

                # 3. Analyze Opportunity
                symbol = random.choice(self.watched_symbols)
                price = self.prices[symbol]
                print(f"Analyzing {symbol} at {price:.2f}...")

                decision = self._analyze_stock(symbol, price)
                
                if decision:
                    action = decision.get("action", "HOLD").upper()
                    reason = decision.get("reason", "No reason provided")
                    stop_loss = float(decision.get("stop_loss", 0.0))
                    take_profit = float(decision.get("take_profit", 0.0))
                    
                    if action == "BUY":
                        # Dynamic Position Sizing based on Risk
                        # Risk per share = Entry - StopLoss
                        # Total Risk Allowed = 1-2% of Portfolio Balance
                        
                        risk_per_share = price - stop_loss
                        if risk_per_share > 0:
                            portfolio_balance = status["balance"]
                            risk_amount = portfolio_balance * 0.02 # 2% risk
                            qty = int(risk_amount / risk_per_share)
                            
                            # Sanity check: cap at 10% of portfolio just in case SL is too tight
                            # max_capital = portfolio_balance * 0.10
                            # if qty * price > max_capital:
                            #     qty = int(max_capital / price)
                            
                            if qty > 0:
                                success, msg = self.portfolio.execute_trade("BUY", symbol, price, qty, reason, stop_loss=stop_loss)
                                if success:
                                    print(f"Executed BUY: {msg}")
                                else:
                                    print(f"BUY Failed: {msg}")
                            else:
                                print(f"Skipping BUY: Calculated quantity is 0 (Risk too high or SL too close)")
                        else:
                            print(f"Skipping BUY: Invalid Stop Loss {stop_loss} for Price {price}")

                    elif action == "SELL":
                        # For SELL, we just close the position if we have one
                        # The agent might suggest selling based on news even if SL isn't hit
                        qty = decision.get("quantity", 0) # Use agent suggestion or sell all?
                        # Let's check current position
                        current_pos = list(filter(lambda p: p['symbol'] == symbol, status['positions']))
                        if current_pos:
                            qty_to_sell = current_pos[0]['qty'] # Sell all for now
                            success, msg = self.portfolio.execute_trade("SELL", symbol, price, qty_to_sell, reason)
                            if success:
                                print(f"Executed SELL: {msg}")
                        else:
                            print("Signal SELL but no position held.")
                    else:
                        print(f"Decision: {action} - {reason}")

                # Sleep interval
                time.sleep(10) 
                
            except Exception as e:
                print(f"Error in trading loop: {e}")
                time.sleep(5)

    def _analyze_stock(self, symbol, current_price=0.0):
        symbol_context = f"{symbol} (Current Price: {current_price})"
        
        if not CREWAI_AVAILABLE:
            # Fallback: "Heuristic AI" Mode (News-Driven without LLM)
            # Use the real SearchTool to get news, then apply basic sentiment logic
            try:
                from tools.search_tool import SearchTool
                tool = SearchTool()
                news_json = tool._run(symbol)
                news_items = json.loads(news_json)
                
                sentiment_score = 0
                bullish_keywords = ["buy", "gain", "jump", "growth", "profit", "rise", "record", "high", "upgrade"]
                bearish_keywords = ["sell", "loss", "drop", "fall", "crash", "down", "low", "downgrade", "weak"]
                
                headlines = []
                for item in news_items:
                    title = item.get("title", "").lower()
                    headlines.append(title)
                    for word in bullish_keywords:
                        if word in title:
                            sentiment_score += 1
                    for word in bearish_keywords:
                        if word in title:
                            sentiment_score -= 1
                
                print(f"  > News Analysis for {symbol}: Score {sentiment_score}")
                # print(f"  > Headlines: {headlines[:2]}") # Debug
                
                action = "HOLD"
                confidence = 0.5
                reason = "News sentiment is neutral."
                
                if sentiment_score >= 1:
                    action = "BUY"
                    confidence = 0.7 + (min(sentiment_score, 5) * 0.05)
                    reason = f"Positive news sentiment (Score: {sentiment_score})"
                elif sentiment_score <= -1:
                    action = "SELL"
                    confidence = 0.7 + (abs(min(sentiment_score, -5)) * 0.05)
                    reason = f"Negative news sentiment (Score: {sentiment_score})"
                    
                # Calculate SL/TP
                stop_loss = current_price * 0.95 if current_price > 0 else 0
                take_profit = current_price * 1.10 if current_price > 0 else 0
                
                return {
                    "action": action,
                    "quantity": random.randint(1, 10), # Will be overridden by risk manager
                    "stop_loss": stop_loss,
                    "take_profit": take_profit,
                    "confidence": confidence,
                    "reason": reason
                }
                
            except Exception as e:
                print(f"Heuristic Analysis Failed: {e}")
                # Fallback to random if search fails
                actions = ["BUY", "SELL", "HOLD"]
                action = random.choice(actions)
                return {
                    "action": action,
                    "quantity": random.randint(1, 10),
                    "stop_loss": current_price * 0.95,
                    "take_profit": current_price * 1.10,
                    "confidence": 0.5,
                    "reason": "Random fallback (News fetch error)"
                }

        try:
            agents = trading_agents()
            tasks = trading_tasks()
            
            researcher = agents.news_researcher()
            analyst = agents.market_analyst()
            trader = agents.trader()
            
            research_task = tasks.research_news(researcher, symbol_context)
            analysis_task = tasks.analyze_sentiment(analyst, symbol_context)
            trade_task = tasks.recommend_trade(trader, symbol_context)
            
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
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                     # Try to clean up common json errors from LLMs
                    import ast
                    try:
                        return ast.literal_eval(json_str)
                    except:
                        print(f"Failed to parse JSON: {json_str}")
                        return None
            else:
                print(f"Could not parse JSON from Crew output: {result_str}")
                return None
                
        except Exception as e:
            print(f"CrewAI Execution Error: {e}")
            return None
