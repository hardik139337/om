from crewai import Task

class TradingTasks:
    def research_news(self, agent, stock_symbol):
        return Task(
            description=f'Search for the latest news and major events regarding {stock_symbol}. Focus on financial reports, market trends, and any breaking news from the last 7 days.',
            agent=agent,
            expected_output='A summary of the latest news and key events affecting the stock.'
        )

    def analyze_sentiment(self, agent, stock_symbol):
        return Task(
            description=f'Analyze the sentiment of the gathered news for {stock_symbol}. Determine if the overall sentiment is bullish, bearish, or neutral, and identify key risk factors.',
            agent=agent,
            expected_output='A detailed sentiment analysis report including a score (0-10) and key takeaways.'
        )

    def recommend_trade(self, agent, stock_symbol):
        return Task(
            description=f'Based on the news summary and sentiment analysis for {stock_symbol}, provide a clear recommendation: BUY, SELL, or HOLD. '
                        f'You must also recommend a quantity (simulate a percentage of portfolio, e.g., 1-100 shares), a "stop_loss" price (critical), and a "take_profit" price. '
                        f'Return the output strictly as a JSON object with keys: "action" (BUY/SELL/HOLD), "quantity" (int), "stop_loss" (float), "take_profit" (float), "confidence" (0-1), "reason" (string). '
                        f'Do not add any markdown formatting.',
            agent=agent,
            expected_output='A valid JSON object string. Example: {"action": "BUY", "quantity": 50, "stop_loss": 140.5, "take_profit": 160.0, "confidence": 0.85, "reason": "Positive earnings report"}'
        )

def trading_tasks():
    return TradingTasks()
