
import os
import requests

class NewsAPIProvider:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("NEWSAPI_KEY")
        self.base = "https://newsapi.org/v2/everything"

    def fetch(self, query: str, days: int=2):
        if not self.api_key:
            return []
        params = {
            "q": f'"{query}" OR "{query}"',
            "language": "es",
            "pageSize": 30,
            "from": None,
            "sortBy": "relevancy",
            "apiKey": self.api_key
        }
        try:
            r = requests.get(self.base, params=params, timeout=15)
            j = r.json()
            articles = j.get("articles", [])
            out = []
            for a in articles:
                out.append({
                    "title": a.get("title"),
                    "url": a.get("url"),
                    "publishedAt": a.get("publishedAt"),
                    "source": a.get("source", {}).get("name"),
                    "description": a.get("description")
                })
            return out
        except Exception:
            return []
