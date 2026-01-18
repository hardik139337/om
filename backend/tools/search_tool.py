import json
import requests
import xml.etree.ElementTree as ET

try:
    from crewai_tools import BaseTool
except ImportError:
    # Fallback for when crewai/langchain fails due to Python 3.14/Pydantic issues
    # This allows individual testing of the tool logic without the full framework
    class BaseTool:
        name: str = "Search"
        description: str = "Placeholder"
        def _run(self, query: str): pass

class SearchTool(BaseTool):
    name: str = "Search"
    description: str = "Useful to search for real-time news and articles about a specific stock or topic. Returns a list of latest headlines with URLs."

    def _run(self, query: str) -> str:
        try:
            # Fetch Google News RSS
            url = f"https://news.google.com/rss/search?q={query}+stock+news&hl=en-IN&gl=IN&ceid=IN:en"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            # Parse XML
            root = ET.fromstring(response.content)
            items = []
            
            # Extract top 5 items
            for item in root.findall('.//item')[:5]:
                title = item.find('title').text if item.find('title') is not None else "No Title"
                link = item.find('link').text if item.find('link') is not None else "No Link"
                pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ""
                
                items.append({
                    "title": title,
                    "link": link,
                    "pub_date": pub_date
                })
            
            if not items:
                return json.dumps([{"title": "No recent news found", "link": url}])
                
            return json.dumps(items)
            
        except Exception as e:
            return json.dumps([
                {"error": str(e), "fallback": f"https://news.google.com/rss/search?q={query}"}
            ])

def search_tool():
    return SearchTool()
