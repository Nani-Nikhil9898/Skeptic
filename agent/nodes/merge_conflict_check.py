from agent.state import ResearchState
from agent.tools.llm import invoke_text

CONFLICT_CHECK_PROMPT = """Below are search results gathered for different sub-questions of a research task. 
Identify any results that directly contradict each other on a specific fact (e.g. different numbers, dates, or claims about the same thing).

Results:
{results}

List each conflict as one short line describing what disagrees and which sources are involved (e.g. "Source 2 and Source 5 
disagree on the release date"). 
If there are no conflicts, respond with exactly: none
"""

def format_results_numbered(results: list) -> str:
    return "\n".join(f"[{i}] {r.title} -- {r.content}" for i, r in enumerate(results))


def merge_conflict_check(state: ResearchState) -> dict:
    prompt = CONFLICT_CHECK_PROMPT.format(results=format_results_numbered(state["results"]))
    response = invoke_text(prompt)

    if response.strip().lower() == "none":
        return {"conflicts": []}

    conflicts = [line.strip("- ").strip() for line in response.strip().split("\n") if line.strip()]
    return {"conflicts": conflicts}
