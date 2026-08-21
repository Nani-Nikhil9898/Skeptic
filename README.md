# Skeptic

Self-correcting research agent with citation verification, over live web data.

Give it a question, and instead of answering in one shot, it plans, searches, writes a draft, checks its own citations, and critiques its own work - deciding on its own whether it needs to search again, rewrite, or stop. Built with LangGraph, Gemini, and Tavily.

## Why this exists

Most RAG/agent demos stop at "search, then generate." This one goes a step further: after writing a draft, it reflects on its own output and decides *why* it's not good enough yet - is something factually missing (go search again), or is the writing/citations just bad (fix it without searching again)? That distinction is the core design decision here, and it took a few iterations to get right.

It started as a raw Python version - no frameworks, just `while` loops and hand-rolled state - before being rebuilt on LangGraph. Rebuilding it that way was deliberate: it's a lot easier to trust what a framework is doing for you once you've built the same thing by hand first.

## How it works

```
question
   │
   ▼
planner ──► classifies the domain, breaks the question into sub-questions
   │
   ▼
search (parallel, one branch per sub-question)
   │
   ▼
conflict check ──► flags sources that directly contradict each other
   │
   ▼
writer ──► drafts an answer with [n] citations
   │
   ▼
citation check ──► do the citations exist? do they actually support the claim?
   │
   ▼
reflector ──► is this good enough?
   │
   ├── yes ──────────────────────────────► done
   │
   ├── no, missing info ──► search again ──► (back to conflict check)
   │
   └── no, bad writing ──► revise ─────────► (back to reflector)
```

The loop is bounded by three separate limits, not one:

| Limit | Caps |
|---|---|
| `MAX_SEARCH_ROUNDS` | how many times the reflector can ask for a fresh search |
| `MAX_SEARCH_CALLS` | the actual number of Tavily calls made (a round can fire 1–4 searches at once) |
| `MAX_REVISIONS` | how many times the writing can be revised without new search |

Originally this was one shared counter. It turned out a "revise the wording" retry and a "go search again" retry cost wildly different amounts - one LLM call vs. several parallel API calls plus a full re-run of the pipeline - so a single cap didn't actually protect against the thing that mattered, which was runaway API usage on a free tier.

## Project layout

```
agent/
  state.py              graph state + the Pydantic schemas for structured LLM output
  graph.py               StateGraph wiring: nodes, edges, conditional routing
  nodes/
    planner.py
    search.py             one search branch - LangGraph's Send() fans this out in parallel
    merge_conflict_check.py
    writer.py
    citation_verifier.py  structural check (do citations exist) + semantic check (do they hold up)
    reflector.py
    reviser.py
    increment_search_round.py
  tools/
    llm.py                 Gemini client + helpers
    search.py               Tavily wrapper
main.py                   simple CLI loop
langgraph.json             config for `langgraph dev` / LangGraph Studio
examples/                 a few real run write-ups, see below
```

## Running it

```bash
uv sync
uv run main.py
```

You'll need a `.env` with `GEMINI_API_KEY` and `TAVILY_API_KEY`. If `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` are set, every run traces to LangSmith automatically - LangGraph does this on its own, no extra code needed.

To poke at the graph visually instead of the CLI:

```bash
uv run langgraph dev
```

## Example runs

`examples/` has four real runs, written up from the actual LangSmith traces rather than pasted in raw. They're worth reading because the agent doesn't behave identically every time:

- **run-01** - a broad question needing three search rounds and two revision passes before the reflector was satisfied. This is the design working end to end.
- **run-02** - a fast-moving question about current model pricing that never converged. The reflector kept asking for more search even after flagging a word-count violation and hallucinated content - it should have recognized those as writing problems and revised instead. Left in on purpose, because it's a real gap, not a polished success story.
- **run-03** - one search round, two revision passes to fix a bad citation, converges cleanly.
- **run-04** - a narrow, well-established question, one pass, no retries at all.

The pattern across them: narrow, well-established questions tend to finish fast; broad or fast-moving ones can spiral without necessarily resolving. run-02 is the clearest example of where this still needs work.

## Things that were genuinely annoying to figure out

A few notes for future-me, or anyone else who hits the same walls:

- **Writing to a plain state field from multiple parallel branches at once throws `InvalidUpdateError`.** LangGraph needs a reducer (`Annotated[..., operator.add]`) to merge concurrent writes safely - a plain field can only be written by one node per step. This is why `increment_search_round` is its own tiny node instead of just bumping a counter inside `search`, which runs N times in parallel per round.
- **LangGraph Studio treats every state field as a required input by default**, which meant filling in 8+ fields by hand for every test run. Defining `input_schema` / `output_schema` on `StateGraph` fixed it - Studio now only asks for the question.
- **`llm.invoke(prompt).content` isn't always a plain string** - Gemini can return it as a list of content blocks instead. There's a small helper in `tools/llm.py` that normalizes this so every node doesn't have to handle both shapes.

## What's not in here

No memory across separate questions - every run starts fresh. No multi-agent/persona setup - this answers one question thoroughly rather than representing multiple viewpoints, which didn't seem like the right fit for a general-purpose research tool. Search depth is hardcoded to Tavily's basic tier rather than left for the model to choose, mostly to keep an eye on API usage.