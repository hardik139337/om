from crewai_tools import BaseTool
import json

class SearchTool(BaseTool):
    name: str = "Search"
    description: str = "Useful to search for news and articles about a specific topic. Returns a list of URLs."

    def _run(self, query: str) -> str:
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.news(query, max_results=5))
                return json.dumps(results)
        except ImportError:
            # Fallback: Construct Google News RSS URL or similar
            # Since we can't actually search without a library/API, we'll return a helpful message 
            # or a direct link that the Scraper might be able to handle if it was smarter.
            # But for the Agent, let's return a "Mock" result or try to use a standard library if possible.
            # Actually, let's just return a Google News URL that the scraper might process if it supports it.
            return json.dumps([
                {"title": f"Google News search for {query}", "link": f"https://www.google.com/search?q={query}&tbm=nws"}
            ])

def search_tool():
    return SearchTool()
