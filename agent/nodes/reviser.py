from agent.state import ResearchState
from agent.tools.llm import invoke_text

REVISER_PROMPT = """You previously wrote a draft answer to a research question. A reviewer found specific problems with it. 
Rewrite the draft to fix exactly what's listed below -- do not introduce new claims that aren't supported by the search results.

Question: {question}

Previous draft:
{draft}

What the reviewer flagged as missing or wrong:
{missing}

Search results (same as before -- no new information was gathered):
{results}

Write the corrected answer, keeping the same [n] citation + "Sources" list format.
"""


def format_results(results: list) -> str:
    return "\n".join(f"[{i}] {r.title} -- {r.url}\n    {r.content}" for i, r in enumerate(results))

def reviser(state: ResearchState) -> dict:
    critique = state["critique"]
    missing_text = "\n".join(f"- {m}" for m in critique.missing) or "- (no specific items listed)"

    prompt = REVISER_PROMPT.format(
        question=state["question"],
        draft=state["draft"],
        missing=missing_text,
        results=format_results(state["results"]),
    )
    draft = invoke_text(prompt)
    return {"draft": draft, "revision_count": state.get("revision_count", 0) + 1}