import operator
from typing import Annotated
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


# Schemas -- Structured LLM Outputs

class SearchResult(BaseModel):
    query: str
    title: str
    url: str
    content: str

class ResearchPlan(BaseModel):
    domain: str | None = None
    sub_questions: list[str]

class Critique(BaseModel):
    is_sufficient: bool
    needs_new_search: bool
    missing: list[str] = Field(default_factory=list)
    follow_up_queries: list[str] = Field(default_factory=list)

class CitationReport(BaseModel):
    valid_citations: list[int] = Field(default_factory=list)
    invalid_citations: list[int] = Field(default_factory=list)
    unsupported_citations: list[int] = Field(default_factory=list)



# Graph State
class ResearchInput(TypedDict):
    question: str

class ResearchOutput(TypedDict):
    question: str
    draft: str
    citation_report: CitationReport

class ResearchState(TypedDict):
    question: str
    domain: str | None
    plan: list[str]
    results: Annotated[list[SearchResult], operator.add]
    conflicts: list[str]
    draft: str
    citation_report: CitationReport
    critique: Critique
    revision_count: int                                     # number of reviser runs
    search_round_count: int                                 # number of search retry runs
    search_call_count: Annotated[int, operator.add]         # total number of search api calls