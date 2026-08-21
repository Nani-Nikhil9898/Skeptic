import re
from pydantic import BaseModel
from agent.state import CitationReport, ResearchState
from agent.tools.llm import get_structured_llm

CITATION_PATTERN = re.compile(r"\[([\d,\s]+)\]")

class UnsupportedList(BaseModel):
    unsupported_citations: list[int]

CIATION_VERIFIER_PROMPT = """Below is a draft answer with citation markers, and the numbered sources those markers refer to. 
For each citation number listed under "Citations to check", determine whether the source at that index actually supports the 
claim it's attached to in the draft.

Draft:
{draft}

Sources:
{results}

Citations to check: {citation_numbers}

Return the subset of "Citations to check" that do NOT hold up -- i.e. the source doesn't actually support the claim next to that 
citation marker.
"""

llm = get_structured_llm(UnsupportedList)

def format_results_numbered(results: list) -> str:
    return "\n".join(f"[{i}] {r.title} -- {r.content}" for i, r in enumerate(results))

def citation_verifier(state: ResearchState) -> dict:
    draft = state["draft"]
    results = state["results"]
    num_results = len(results)

    cited = {int(n) for match in CITATION_PATTERN.findall(draft) for n in match.split(",") if n.strip().isdigit()}
    valid = sorted(n for n in cited if 0 <= n < num_results)
    invalid = sorted(n for n in cited if not (0 <= n < num_results))

    if not valid:
        return {
            "citation_report": CitationReport(
                valid_citations=[], invalid_citations=invalid, unsupported_citations=[]
            )
        }

    prompt = CIATION_VERIFIER_PROMPT.format(
        draft=draft,
        results=format_results_numbered(results),
        citation_numbers=valid,
    )
    verifier = llm.invoke(prompt)

    return {
        "citation_report": CitationReport(
            valid_citations=valid,
            invalid_citations=invalid,
            unsupported_citations=verifier.unsupported_citations,
        )
    }