from agent.state import Critique, ResearchState
from agent.tools.llm import get_structured_llm

REFLECTOR_PROMPT = """You are reviewing a draft research answer for completeness and accuracy.

Original question: {question}

Draft answer:
{draft}

Search results the draft was allowed to use:
{results}

Already-tried search queries (don't suggest near-duplicates of these): {seen_queries}
{conflicts_line}{citation_line}
IMPORTANT: Do not trust the draft's own claims about what's missing. The writer is instructed to defensively call out gaps 
even when the search results are marginally sufficient. Check the search results above yourself before deciding.

Example 1 -- WRITING problem: draft has all needed facts but ignores a length/format instruction, or omits a citation for a fact 
that is present in the results above.
-> needs_new_search: false

Example 2 -- MISSING INFORMATION problem: the question asks for something (e.g. a specific date, number, or named entity) and 
NONE of the search results above mention it, even indirectly.
-> needs_new_search: true

Decide whether the draft is sufficient. Distinguish two different kinds of problems:
- If the draft is poorly organized, missing citations, or fails to use information that is present in the search results above, 
that is a WRITING problem: set needs_new_search to false and leave follow_up_queries empty.
- If the draft can't fully answer the question because a fact genuinely is not present in ANY of the search results above, 
that is a MISSING INFORMATION problem: set needs_new_search to true and provide follow_up_queries.

If needs_new_search is true, each follow_up_queries entry must be a complete, standalone search query -- 
ready to send directly to a search engine as-is, not a hint or a fragment. These will be searched exactly as written, with no further refinement.

If the draft is already good, set is_sufficient to true and leave missing / follow_up_queries empty.
"""

reflector_llm = get_structured_llm(Critique)


def format_results(results: list) -> str:
    return "\n".join(f"[{i}] {r.title} -- {r.content}" for i, r in enumerate(results))


def reflector(state: ResearchState) -> dict:
    conflicts = state.get("conflicts", [])
    conflicts_line = (
        "\nUnresolved source conflicts:\n" + "\n".join(f"- {c}" for c in conflicts) + "\n"
        if conflicts
        else ""
    )

    citation_report = state.get("citation_report")
    citation_problems = []
    if citation_report:
        if citation_report.invalid_citations:
            citation_problems.append(
                f"Citations pointing to sources that don't exist: {citation_report.invalid_citations}"
            )
        if citation_report.unsupported_citations:
            citation_problems.append(
                f"Citations that don't actually support their claim: {citation_report.unsupported_citations}"
            )
    citation_line = (
        "\nCitation problems found (treat these as WRITING problems -- fixable by revising, "
        "no new search needed unless the underlying fact truly isn't in the results):\n"
        + "\n".join(f"- {p}" for p in citation_problems) + "\n"
        if citation_problems
        else ""
    )

    prompt = REFLECTOR_PROMPT.format(
        question=state["question"],
        draft=state["draft"],
        results=format_results(state["results"]),
        seen_queries=", ".join(state.get("plan", [])) or "none yet",
        conflicts_line=conflicts_line,
        citation_line=citation_line,
    )
    critique = reflector_llm.invoke(prompt)
    return {"critique": critique}