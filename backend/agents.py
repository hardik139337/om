import os
from crewai import Agent, LLM
from tools.news_scraper import NewsScraperTool
from tools.search_tool import SearchTool
from dotenv import load_dotenv

load_dotenv()

# Configure LLM
llm = LLM(
    model=os.getenv("model"),
    api_key=os.getenv("key"),
    base_url=os.getenv("url")
)

class TradingAgents:
    def news_researcher(self):
        return Agent(
            role='News Researcher',
            goal='Find and summarize relevant news for a given stock symbol.',
            backstory='Expert in searching the web for the latest financial news and identifying key events that could impact stock prices.',
            tools=[SearchTool(), NewsScraperTool()],
            verbose=True,
            llm=llm
        )

    def market_analyst(self):
        return Agent(
            role='Market Analyst',
            goal='Analyze news sentiment and market trends to determine potential impact on the stock.',
            backstory='Seasoned financial analyst capable of interpreting complex market signals and news sentiment.',
            verbose=True,
            llm=llm
        )

    def trader(self):
        return Agent(
            role='Trader',
            goal='Provide a buy, sell, or hold recommendation based on research and analysis.',
            backstory='Experienced trader who makes data-driven decisions to maximize returns while managing risk.',
            verbose=True,
            llm=llm
        )

def trading_agents():
    return TradingAgents()
