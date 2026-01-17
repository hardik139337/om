from crewai_tools import BaseTool
# Note: In a real scenario, you usually need a Search Tool to find URLs, and then Crawl4AI to read them.
# For this simplified version, we might assume the agent can accept a URL or we integrate a searcher.
# However, CrewAI has a SerperDevTool. Let's create a custom tool that uses crawl4ai.

import asyncio
from crawl4ai import AsyncWebCrawler

class NewsScraperTool(BaseTool):
    name: str = "NewsScraper"
    description: str = "Useful to scrape content from news websites. Input should be a URL."

    def _run(self, url: str) -> str:
        # Crawl4AI is async, so we need to run it in an event loop
        return asyncio.run(self._crawl(url))

    async def _crawl(self, url: str) -> str:
        async with AsyncWebCrawler(verbose=True) as crawler:
            result = await crawler.arun(url=url)
            return result.markdown

# Also, we likely need a Search Tool. 
# If the user didn't specify Serper, we can add a placeholder or ask for it.
# For now, we will expose this Scraper.
