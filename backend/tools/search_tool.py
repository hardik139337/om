# from crewai_tools import BaseTool # Deprecated or moved
from crewai.tools import BaseTool
import json

class SearchTool(BaseTool):
    name: str = "Search"
    description: str = "Useful to search for news and articles about a specific topic. Returns a list of JSON objects with 'title', 'date', 'body', 'link' (url)."

    def _run(self, query: str) -> str:
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.news(query, max_results=5))
                return json.dumps(results)
        except Exception as e:
            # Fallback if DDGS fails
            print(f"Search failed: {e}")
            return json.dumps([
                {"title": f"Google Search for {query}", "url": f"https://www.google.com/search?q={query}"}
            ])

def search_tool():
    return SearchTool()
