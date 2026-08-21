from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from agent.nodes.increment_search_round import increment_search_round
from agent.nodes.citation_verifier import citation_verifier
from agent.nodes.merge_conflict_check import merge_conflict_check
from agent.nodes.planner import planner
from agent.nodes.reflector import reflector
from agent.nodes.reviser import reviser
from agent.nodes.search import search
from agent.nodes.writer import writer
from agent.state import ResearchState, ResearchInput, ResearchOutput

MAX_REVISIONS = 5
MAX_SEARCH_ROUNDS = 4
MAX_SEARCH_CALLS = 15


def dispatch_search(state: ResearchState):
    return [Send("search", {"query": q}) for q in state["plan"]]

def dispatch_followup_search(state: ResearchState):
    return [Send("search", {"query": q}) for q in state["critique"].follow_up_queries]

def route_after_reflection(state: ResearchState) -> str:
    critique = state["critique"]

    if critique.is_sufficient:
        return END

    if state.get("revision_count", 0) >= MAX_REVISIONS or state.get("search_round_count", 0) >= MAX_SEARCH_ROUNDS or state.get("search_call_count", 0) >= MAX_SEARCH_CALLS:
        return END

    if critique.needs_new_search:
        return "increment_search_round"

    return "reviser"

def build_graph():
    graph = StateGraph(ResearchState, input_schema=ResearchInput, output_schema=ResearchOutput)

    # NODES
    graph.add_node("planner", planner)
    graph.add_node("search", search)
    graph.add_node("merge_conflict_check", merge_conflict_check)
    graph.add_node("writer", writer)
    graph.add_node("citation_verifier", citation_verifier)
    graph.add_node("reflector", reflector)
    graph.add_node("reviser", reviser)
    graph.add_node("increment_search_round", increment_search_round)

    # Edges
    graph.add_edge(START, "planner")

    # Initial fan-out: planner -> N parallel search branches.
    graph.add_conditional_edges("planner", dispatch_search, ["search"])

    # Fan-in: every search branch (initial or retry) feeds the same next node. 
    # LangGraph waits for all Send-dispatched branches to complete before firing it.
    graph.add_edge("search", "merge_conflict_check")

    graph.add_edge("merge_conflict_check", "writer")
    graph.add_edge("writer", "citation_verifier")
    graph.add_edge("citation_verifier", "reflector")

    # Router on "reflector": END, "reviser", or "increment_search_round".
    graph.add_conditional_edges(
        "reflector",
        route_after_reflection,
        {"reviser": "reviser", "increment_search_round": "increment_search_round", END: END},
    )

    graph.add_conditional_edges("increment_search_round", dispatch_followup_search, ["search"])

    graph.add_edge("reviser", "reflector")

    return graph.compile()