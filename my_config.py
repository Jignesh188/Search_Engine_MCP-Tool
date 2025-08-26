# NGROK URL for local server (if needed)
NGROK_URL = "https://9089715374b6.ngrok-free.app/"

# List of web search sources
SEARCH_SOURCES = [
    "https://www.bing.com/search?q={query}",
    "https://brave.com/?q={query}",
    "https://www.google.com/search?q={query}"
]

# [NEW] Dedicated source for video search
VIDEO_SEARCH_SOURCE = "https://brave.com/?q=!youtube+{query}"

# User agent for web requests
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"

# Timeout for web requests (seconds)
REQUEST_TIMEOUT = 10