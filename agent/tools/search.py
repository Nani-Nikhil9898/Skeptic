import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

tavily_key = os.getenv("TAVILY_API_KEY")
client = TavilyClient(tavily_key)

def web_search(query: str, topic: str = "general") -> dict:
    return client.search(query=query, search_depth="basic", topic=topic)