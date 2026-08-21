from agent.state import ResearchPlan, ResearchState
from agent.tools.llm import get_structured_llm

PLANNER_PROMPT = """You are a research planner. First, classify the question's domain in a couple of words 
(e.g. "finance", "medicine", "technology", "law", "general") -- use "general" if no specific domain clearly applies. 
Then break the user's question into 2-4 specific, searchable sub-questions that together would fully answer it. 
Avoid vague or overly broad sub-questions -- each one should be answerable with a single web search. Question: {question}"""

planner_llm = get_structured_llm(ResearchPlan)


def planner(state: ResearchState) -> dict:
    prompt = PLANNER_PROMPT.format(question=state["question"])
    plan = planner_llm.invoke(prompt)
    print("Domain:", plan.domain)
    print("Planner queries:")
    for q in plan.sub_questions:
        print(q)
    return {"plan": plan.sub_questions, "domain": plan.domain}
