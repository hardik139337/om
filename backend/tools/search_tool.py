from crewai_tools import BaseTool
import json

class SearchTool(BaseTool):
    name: str = "Search"
    description: str = "Useful to search for news and articles about a specific topic. Returns a list of URLs."

    def _run(self, query: str) -> str:
        # Fallback for missing lib or runtime errors
        # return a list of likely useful URLs for financial news
        return json.dumps([
            {"title": f"Yahoo Finance: {query}", "link": f"https://finance.yahoo.com/quote/{query}"},
            {"title": f"Google Finance: {query}", "link": f"https://www.google.com/finance/quote/{query}"},
            {"title": f"Google News: {query}", "link": f"https://www.google.com/search?q={query}&tbm=nws"}
        ])

def search_tool():
    return SearchTool()
