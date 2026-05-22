import requests
from bs4 import BeautifulSoup


def wikipedia_search(query: str) -> str:
    """Search Wikipedia and return the first paragraph of the top result."""
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "list": "search",
        "srsearch": query,
        "srlimit": 1,
    }
    try:
        r = requests.get(url, params=params, timeout=8)
        r.raise_for_status()
        results = r.json().get("query", {}).get("search", [])
        if not results:
            return f"No Wikipedia results found for '{query}'."
        title = results[0]["title"]
        # Fetch the page extract
        extract_params = {
            "action": "query",
            "format": "json",
            "titles": title,
            "prop": "extracts",
            "exintro": True,
            "explaintext": True,
        }
        er = requests.get(url, params=extract_params, timeout=8)
        er.raise_for_status()
        pages = er.json().get("query", {}).get("pages", {})
        page = next(iter(pages.values()))
        extract = page.get("extract", "No extract available.")
        return f"[Wikipedia: {title}]\n{extract[:1500]}"
    except Exception as e:
        return f"Wikipedia search failed: {e}"


def fetch_url(url: str) -> str:
    """Fetch a URL and return plain text (first 2000 chars)."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (research-agent/1.0)"}
        r = requests.get(url, headers=headers, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        text = " ".join(soup.get_text(separator=" ").split())
        return text[:2000]
    except Exception as e:
        return f"fetch_url failed for {url}: {e}"


def calculator(expression: str) -> str:
    """Evaluate a safe math expression and return the result."""
    allowed = set("0123456789+-*/.()** ")
    if any(c not in allowed for c in expression):
        return "Error: unsafe expression."
    try:
        result = eval(expression, {"__builtins__": {}})  # noqa: S307
        return str(result)
    except Exception as e:
        return f"Calculation error: {e}"
