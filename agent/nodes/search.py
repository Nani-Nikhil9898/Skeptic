from agent.state import ResearchState, SearchResult
from agent.tools.search import web_search

def search(state: dict) -> dict:
    query = state["query"]
    response = web_search(query)

    results = [
        SearchResult(
            query=query,
            title=item.get("title", ""),
            url=item.get("url", ""),
            content=item.get("content", ""),
        )
        for item in response.get("results", [])
    ]
    return {"results": results, "search_call_count": 1}