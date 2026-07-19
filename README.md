# AI-Driven Energy Supply Chain Resilience — full prototype

A working prototype for the "AI-Driven Energy Supply Chain Resilience for
Import-Dependent Economies" challenge, covering all six requested capability areas:

| Brief requirement | Implementation |
|---|---|
| Agentic AI / multi-agent systems | 5 orchestrated agents (risk intelligence, knowledge graph, disruption modeller, procurement orchestrator, SPR optimiser) — see the live agent log in the UI |
| RAG over geopolitical and commodity intelligence | `rag_agent.py` — TF-IDF retrieval over Tavily live search results (or a curated local corpus if no API key is set) |
| LLMs for policy and news signal extraction | `rag_agent.py` — Groq (Llama 3.3) structured JSON extraction, with Gemini as a fallback, and a rule-based extractor as a last-resort so the demo never goes blank |
| Knowledge graphs (supplier-route-risk-refinery) | `knowledge_graph.py` — NetworkX graph with `OWNS` / `SUPPLIED_BY` / `EXPOSED_TO` relationships, queryable and visualized in-app |
| Geospatial intelligence (AIS vessel tracking) | `geospatial.py` — **simulated** vessel positions along real shipping corridor waypoints. See "Honest scope note" below |
| Predictive analytics and scenario simulation | `simulator.py` — NetworkX max-flow disruption modelling, cost-ranked procurement, SPR drawdown math |

## Honest scope note on geospatial data

Live AIS satellite tracking requires a **paid subscription** (Spire, MarineTraffic,
Windward, etc.) that most hackathon teams won't have access to in 5 days. This build
uses a clearly-labeled **simulation**: real vessel types, real corridor waypoints,
positions computed by interpolation along those routes. This is the standard,
defensible approach for a hackathon — be upfront about it with judges rather than
implying it's live data. Swapping in a real provider later is a one-file change
(`geospatial.py`'s `get_vessel_positions()` becomes an API call; nothing downstream
changes).

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

### Optional: enable live LLM/search calls

Without API keys the app runs fully offline using a curated local news corpus and a
rule-based signal classifier — reliable for a live demo with flaky wifi. To enable
the real pipeline, set environment variables before running:

```bash
export GROQ_API_KEY="your_groq_key"
export GEMINI_API_KEY="your_gemini_key"
export TAVILY_API_KEY="your_tavily_key"   # optional — falls back to local corpus without it
streamlit run app.py
```

The sidebar shows a live status line (🟢/⚪) for each key so you always know which
path is active during the demo.

## What's inside

- **`data.py`** — refineries, corridors, alternative suppliers, SPR data, a curated
  news corpus (for RAG fallback), simulated vessel routes, and knowledge graph triples.
- **`simulator.py`** — deterministic engine: NetworkX max-flow disruption modelling,
  procurement cost ranking, SPR drawdown math. Kept separate from any LLM so the
  arithmetic is auditable — LLMs decide *what* scenario to run, never do the math.
- **`rag_agent.py`** — the RAG + LLM pipeline: Tavily search (or local corpus) →
  TF-IDF retrieval → Groq structured extraction → Gemini fallback → rule-based
  fallback. Three layers of graceful degradation so a demo never breaks.
- **`knowledge_graph.py`** — NetworkX-based knowledge graph and traversal queries
  (e.g. "which refineries are exposed if Hormuz closes").
- **`geospatial.py`** — simulated AIS vessel positions along real corridor routes.
- **`app.py`** — Streamlit dashboard tying it all together: trigger panel (preset
  scenarios or live headline analysis), live agent log, and five result tabs
  (Procurement, SPR drawdown, Knowledge graph, Geospatial, Network map).

## The 5 agents

1. **Geopolitical Risk Intelligence Agent** — either classifies a preset scenario, or
   (live mode) runs the full RAG + LLM pipeline on a real headline you paste in.
2. **Knowledge Graph Agent** — traverses supplier → refinery → corridor → risk
   relationships to show exposure before running the simulation.
3. **Disruption Scenario Modeller** — updates the NetworkX graph and recomputes
   max-flow to quantify the national shortfall.
4. **Adaptive Procurement Orchestrator** — ranks alternative suppliers by landed cost,
   filtering out suppliers on the same disrupted corridor, flagging grade compatibility.
5. **Strategic Reserve Optimisation Agent** — computes SPR drawdown % and days needed
   to bridge the gap until the first alternative cargo arrives.

## Judging-criteria alignment

- **Innovation / Technical excellence**: full agentic pipeline from live text input
  through RAG, LLM extraction, knowledge graph traversal, graph-based simulation, and
  optimization — with real fallback logic, not just a happy-path demo.
- **Business impact**: targets the brief's headline metric directly — cutting response
  time from 47 days to minutes — and produces an executable rerouting table plus an
  SPR decision with a clear verdict.
- **Scalability**: every data layer (refineries, corridors, suppliers, KG triples,
  vessel routes, news corpus) is a pure data file — extending coverage is a data change,
  not a code change.
- **Geospatial evidence depth**: real corridor coordinates, real vessel types, an
  honest and clearly-labeled simulation layer rather than an overstated claim.
