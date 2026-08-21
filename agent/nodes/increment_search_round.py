from agent.state import ResearchState


def increment_search_round(state: ResearchState) -> dict:
    return {"search_round_count": state.get("search_round_count", 0) + 1}