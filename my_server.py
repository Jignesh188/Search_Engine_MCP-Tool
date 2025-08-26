# my_server.py
"""
Custom Search Engine Server
- Uses multiple search sources (Bing, Brave, Google) for web and video
- Combines and ranks results
- Returns most accurate answer with sources
- No API keys required
"""

import sys
import io
import requests
from bs4 import BeautifulSoup
from urllib.parse import unquote
from fastmcp import FastMCP, Context
from my_config import SEARCH_SOURCES, VIDEO_SEARCH_SOURCE, USER_AGENT, REQUEST_TIMEOUT

# --- Existing setup (unchanged) ---
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

mcp = FastMCP("Custom Search Engine Server")

headers = {"User-Agent": USER_AGENT}

# --- Existing fetch_search_results function (unchanged) ---
def fetch_search_results(url: str, query: str) -> list:
    """Fetch and parse web search results from a given search engine URL."""
    try:
        search_url = url.format(query=requests.utils.quote(query))
        resp = requests.get(search_url, headers=headers, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        # (All the existing parser logic for Bing, Brave, Google remains here, unchanged)
        # Bing Parser
        if "bing.com" in url:
            for item in soup.select("li.b_algo"):
                title_tag = item.select_one("h2 > a")
                link_tag = item.select_one("h2 > a")
                snippet_tag = item.select_one(".b_caption p")
                if title_tag and link_tag:
                    title = title_tag.get_text(strip=True)
                    link = link_tag.get('href', "")
                    snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
                    results.append({"title": title, "link": link, "snippet": snippet, "source": "Bing"})
        # Brave Parser
        elif "brave.com" in url and "!youtube" not in url:
            for item in soup.select("div.result.results_links_deep.web-result"):
                title_tag = item.select_one("a.result__a")
                link_tag = item.select_one("a.result__a")
                snippet_tag = item.select_one("a.result__snippet")
                if title_tag and link_tag:
                    title = title_tag.get_text(strip=True)
                    link_raw = link_tag.get('href', "")
                    link = unquote(link_raw.split('uddg=')[-1]) if 'uddg=' in link_raw else link_raw
                    snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
                    results.append({"title": title, "link": link, "snippet": snippet, "source": "Brave"})
        # Google Parser
        elif "google.com" in url:
            for item in soup.select("div.g"):
                title_tag = item.select_one("h3")
                link_tag = item.select_one("a")
                snippet_container = item.select_one('div[data-sncf="1"]')
                snippet = snippet_container.get_text(strip=True) if snippet_container else ""
                if title_tag and link_tag:
                    title = title_tag.get_text(strip=True)
                    link = link_tag.get('href', "")
                    if link.startswith("/url?q="):
                        from urllib.parse import parse_qs, urlparse
                        link = parse_qs(urlparse(link).query).get('q', [""])[0]
                    results.append({"title": title, "link": link, "snippet": snippet, "source": "Google"})
        return results
    except Exception as e:
        print(f"Error fetching web results from {url}: {e}", file=sys.stderr)
        return []

# --- [NEW] Function to fetch YouTube video results ---
def fetch_video_results(url: str, query: str) -> list:
    """Fetch and parse video results specifically."""
    try:
        search_url = url.format(query=requests.utils.quote(query))
        resp = requests.get(search_url, headers=headers, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        videos = []
        # Selectors for Brave's video results page
        for item in soup.select("div.zci-videos--wrapper .tile--vid"):
            title_tag = item.select_one(".tile--vid__title > a")
            link_tag = item.select_one(".tile--vid__title > a")

            if title_tag and link_tag:
                title = title_tag.get_text(strip=True)
                link = link_tag.get("href", "")
                # Clean up the Brave redirect URL to get the direct YouTube link
                if "youtube.com/watch?v=" in link:
                    videos.append({"title": title, "link": link})
        return videos
    except Exception as e:
        print(f"Error fetching video results from {url}: {e}", file=sys.stderr)
        return []

# --- Existing web search tool (unchanged) ---
@mcp.tool()
def search_web(query: str, max_results: int = 5, ctx: Context = None) -> dict:
    """Search multiple web engines and return combined, ranked results."""
    all_results = []
    for url in SEARCH_SOURCES:
        results = fetch_search_results(url, query)
        all_results.extend(results)
    source_rank = {"Bing": 0, "Brave": 1, "Google": 2}
    ranked = sorted(all_results, key=lambda x: source_rank.get(x['source'], 99))
    return {"query": query, "results": ranked[:max_results]}

# --- [NEW] MCP tool for video search ---
@mcp.tool()
def search_videos(query: str, max_results: int = 3, ctx: Context = None) -> dict:
    """Searches for relevant YouTube videos and returns the top results."""
    videos = fetch_video_results(VIDEO_SEARCH_SOURCE, query)
    return {"query": query, "videos": videos[:max_results]}

if __name__ == "__main__":
    mcp.run()










