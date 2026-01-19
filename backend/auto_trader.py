import time
import threading
import json
import random
import re
from datetime import datetime
from portfolio import Portfolio

# Try imports
try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False
    print("WARNING: yfinance not found. AutoTrader will fail to fetch real prices.")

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
        # Indian Market Symbols (NSE)
        self.watched_symbols = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "TATAMOTORS.NS"]
        self.prices = {}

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
        if YFINANCE_AVAILABLE:
            try:
                ticker = yf.Ticker(symbol)
                # fast_info is faster than history
                price = ticker.fast_info.last_price
                if price:
                    self.prices[symbol] = price
                    return price
            except Exception as e:
                print(f"Error fetching price for {symbol}: {e}")
        
        # Fallback simulation if YF fails
        base = self.prices.get(symbol, 1000.0)
        fluctuation = random.uniform(-0.01, 0.01)
        new_price = base * (1 + fluctuation)
        self.prices[symbol] = new_price
        return new_price

    def _run_loop(self):
        print("Auto-Trader Loop Started")
        while self.running:
            try:
                # 1. Update prices for ALL watched symbols + held positions
                # This ensures we have fresh data for portfolio valuation
                all_symbols = set(self.watched_symbols) | set(self.portfolio.data["positions"].keys())
                for s in all_symbols:
                    self._get_current_price(s)
                
                # 2. Check Portfolio Status
                status = self.portfolio.get_status(self.prices)
                
                if status["target_reached"]:
                    print(f"SUCCESS: Profit Target of {status['target_amount']} Reached! Stopping trading.")
                    self.running = False
                    break
                
                if status.get("drawdown_hit", False):
                    print("RISK ALERT: Max Drawdown Limit Hit! Stopping trading to preserve capital.")
                    self.running = False
                    break

                # 3. Check Stop Losses (Continuous Monitoring)
                triggered_stops = self.portfolio.check_stop_losses(self.prices)
                for symbol, qty, price, reason in triggered_stops:
                    print(f"EXECUTING STOP LOSS for {symbol}")
                    self.portfolio.execute_trade("SELL", symbol, price, qty, reason)

                # 4. Analyze Opportunity (One symbol at a time to respect rate limits/tokens)
                symbol = random.choice(self.watched_symbols)
                price = self.prices.get(symbol, 0.0)
                
                if price > 0:
                    print(f"Analyzing {symbol} at {price:.2f}...")
                    decision = self._analyze_stock(symbol, price)
                    
                    if decision:
                        action = decision.get("action", "HOLD").upper()
                        reason = decision.get("reason", "No reason provided")
                        stop_loss = float(decision.get("stop_loss", 0.0))
                        
                        if action == "BUY":
                            # Dynamic Position Sizing based on Risk
                            # Calculate quantity so that if SL is hit, we only lose X% of capital
                            # Using 1.5% risk rule per trade logic inside portfolio.check_risk
                            # But we need to propose a quantity.
                            
                            risk_per_share = price - stop_loss
                            if risk_per_share > 0:
                                portfolio_balance = status["balance"]
                                risk_amount = portfolio_balance * 0.015 # 1.5% risk target
                                proposed_qty = int(risk_amount / risk_per_share)
                                
                                if proposed_qty > 0:
                                    success, msg = self.portfolio.execute_trade("BUY", symbol, price, proposed_qty, reason, stop_loss=stop_loss)
                                    print(f"BUY Execution: {msg}" if success else f"BUY Rejected: {msg}")
                                else:
                                    print(f"Skipping BUY: Calculated quantity is 0 (Risk too high or SL too close)")
                            else:
                                print(f"Skipping BUY: Invalid Stop Loss {stop_loss:.2f} for Price {price:.2f}")

                        elif action == "SELL":
                            # Check if we hold it
                            current_pos = list(filter(lambda p: p['symbol'] == symbol, status['positions']))
                            if current_pos:
                                qty_to_sell = current_pos[0]['qty'] 
                                success, msg = self.portfolio.execute_trade("SELL", symbol, price, qty_to_sell, reason)
                                print(f"SELL Execution: {msg}")
                            else:
                                print("Signal SELL but no position held.")
                        else:
                            print(f"Decision: {action} - {reason}")

                # Sleep interval - Be polite to APIs
                time.sleep(15) 
                
            except Exception as e:
                print(f"Error in trading loop: {e}")
                time.sleep(5)

    def _analyze_stock(self, symbol, current_price=0.0):
        symbol_context = f"{symbol} (Current Price: {current_price})"
        
        if not CREWAI_AVAILABLE:
            # Fallback: "Heuristic AI" Mode (News-Driven without LLM)
            try:
                from tools.search_tool import SearchTool
                tool = SearchTool()
                # Clean symbol for search (remove .NS)
                search_query = symbol.replace(".NS", "") + " stock news india"
                news_json = tool._run(search_query)
                news_items = json.loads(news_json)
                
                sentiment_score = 0
                bullish_keywords = ["buy", "gain", "jump", "growth", "profit", "rise", "record", "high", "upgrade", "strong", "outperform"]
                bearish_keywords = ["sell", "loss", "drop", "fall", "crash", "down", "low", "downgrade", "weak", "underperform", "concern"]
                
                for item in news_items:
                    title = item.get("title", "").lower()
                    for word in bullish_keywords:
                        if word in title: sentiment_score += 1
                    for word in bearish_keywords:
                        if word in title: sentiment_score -= 1
                
                action = "HOLD"
                reason = "News sentiment is neutral."
                
                # Heuristic Strategy
                if sentiment_score >= 2:
                    action = "BUY"
                    reason = f"Strong Positive news sentiment (Score: {sentiment_score})"
                elif sentiment_score <= -2:
                    action = "SELL"
                    reason = f"Negative news sentiment (Score: {sentiment_score})"
                    
                # Technical Levels (Simulated for Heuristic)
                # Set SL at 2% below current price (tight stop)
                # Set TP at 4% above (2:1 Reward/Risk)
                stop_loss = current_price * 0.98
                take_profit = current_price * 1.04
                
                return {
                    "action": action,
                    "stop_loss": stop_loss,
                    "take_profit": take_profit,
                    "reason": reason
                }
                
            except Exception as e:
                print(f"Heuristic Analysis Failed: {e}")
                return None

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
                verbose=False,
                process=Process.sequential
            )
            
            result_str = str(crew.kickoff())
            
            # Robust JSON parsing
            json_match = re.search(r'\{.*\}', result_str, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    import ast
                    try:
                        return ast.literal_eval(json_str)
                    except:
                        pass
            return None
                
        except Exception as e:
            print(f"CrewAI Execution Error: {e}")
            return None