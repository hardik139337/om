# from crewai_tools import BaseTool
from crewai.tools import BaseTool
import asyncio
from crawl4ai import AsyncWebCrawler

class NewsScraperTool(BaseTool):
    name: str = "NewsScraper"
    description: str = "Useful to scrape content from news websites. Input should be a URL."

    def _run(self, url: str) -> str:
        # Check if there is already a running loop
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(self._crawl(url))
        else:
            return asyncio.run(self._crawl(url))

    async def _crawl(self, url: str) -> str:
        try:
            async with AsyncWebCrawler(verbose=True) as crawler:
                result = await crawler.arun(url=url)
                return result.markdown
        except Exception as e:
            return f"Error scraping {url}: {str(e)}"
