import requests
from ddgs import DDGS


def fetch_page(url):
    try:
        response = requests.get(url, timeout=10)
        return {
            "status": response.status_code,
            "content": response.text[:1000]
        }
    except Exception as e:
        return {"error": str(e)}


def search_web(query):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        return {"results": results}
    except Exception as e:
        return {"error": str(e)}