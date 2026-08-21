from agent.state import ResearchState
from agent.tools.llm import invoke_text

WRITER_PROMPT = """Answer the question using only the search results below. Add a citation [n] after each claim, 
matching the numbered source list. If the results don't fully answer the question, say what's missing instead of guessing. 
{domain_line}{conflicts_line}
Question: {question}

Search results:
{results}

Write a clear, well-organized answer with inline [n] citations, followed by a "Sources" list mapping each [n] to its URL.
"""


def format_results(results: list) -> str:
    return "\n".join(f"[{i}] {r.title} -- {r.url}\n    {r.content}" for i, r in enumerate(results))

def writer(state: ResearchState) -> dict:
    domain_line = (
        f"\nThis is a {state['domain']}-domain question -- prefer official or authoritative "
        f"sources when multiple options support the same claim.\n"
        if state.get("domain")
        else ""
    )
    conflicts = state.get("conflicts", [])
    conflicts_line = (
        "\nNote: the following conflicts were found among the sources -- address them "
        "explicitly in the answer rather than silently picking one side:\n"
        + "\n".join(f"- {c}" for c in conflicts) + "\n"
        if conflicts
        else ""
    )

    prompt = WRITER_PROMPT.format(
        domain_line=domain_line,
        conflicts_line=conflicts_line,
        question=state["question"],
        results=format_results(state["results"]),
    )
    draft = invoke_text(prompt)
    return {"draft": draft}