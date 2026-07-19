import time
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.graph_objects as go

from data import REFINERIES, CORRIDORS, CORRIDOR_SOURCES, SCENARIOS, SPR, NEWS_CORPUS
from simulator import (
    build_base_graph,
    apply_disruption,
    compute_shortfall,
    recommend_procurement,
    spr_drawdown_plan,
    national_bpd,
)
from knowledge_graph import build_kg, full_exposure_report, graph_to_plotly_elements
from geospatial import get_vessel_positions
from rag_agent import extract_risk_signal, TAVILY_API_KEY, GROQ_API_KEY, GEMINI_API_KEY
from ui.theme import inject_classic_ui, render_hero, render_section_title
from ui.motion import flow_map_html, pulse_graph_html


st.set_page_config(page_title="Energy Supply Chain Resilience", layout="wide", page_icon="🛢️")

inject_classic_ui()
render_hero()

# Console palette, mirrored from ui/theme.py, for the plotly figures below.
C_BG = "#0a0e17"
C_PANEL = "#111826"
C_LINE = "#232d40"
C_TEXT = "#e7ecf4"
C_AMBER = "#f2a341"
C_TEAL = "#38d6ab"
C_RED = "#ef5a5a"
C_BLUE = "#5fa8f5"

key_status = (
    f"Groq: {'🟢' if GROQ_API_KEY else '⚪ not set'}  |  "
    f"Gemini: {'🟢' if GEMINI_API_KEY else '⚪ not set'}  |  "
    f"Tavily: {'🟢' if TAVILY_API_KEY else '⚪ not set (using local corpus)'}"
)

for key, default in [
    ("log", []),
    ("result", None),
    ("kg", build_kg()),
    ("vessel_step", 0),
    ("simulation_step", 0),
    ("last_signal", None),
    ("last_evidence", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("### Scenario Control")
    mode = st.radio("Input mode", ["Preset scenario", "Live headline (RAG + LLM)"])

    if mode == "Preset scenario":
        scenario_name = st.selectbox("Scenario", list(SCENARIOS.keys()))
        run_preset = st.button("▶ Run simulation", type="primary", use_container_width=True)
        run_live = False
    else:
        st.caption("Analyzes real evidence through Tavily search + TF-IDF retrieval + Groq/Gemini extraction")
        headline = st.text_area(
            "Headline or event description",
            placeholder="Iran threatens to mine shipping lanes near the Strait of Hormuz",
            height=90,
        )
        preset_query = st.selectbox(
            "Sample query",
            [
                "Iran Hormuz tension news",
                "Houthi Red Sea attacks",
                "Malacca Strait congestion",
                "OPEC+ production cut",
            ],
        )
        run_live = st.button("🔎 Analyze signal", type="primary", use_container_width=True)
        run_preset = False

    st.divider()
    grade_needed = st.selectbox("Crude grade", ["sweet", "medium", "sour"], index=0)
    st.divider()
    st.markdown("### India baseline")
    st.metric("Import dependence", "88%")
    st.metric("SPR cover (days)", "9.5")
    st.metric("Legacy manual response time", "47 days")


# ---------- Workflow header ----------
workflow_steps = [
    ("1. Select signal", "Pick a preset scenario or paste a live headline."),
    ("2. Configure response", "Choose the crude grade and review the corridor."),
    ("3. Run the model", "Apply the disruption and generate the simulation output."),
    ("4. Inspect the graph", "Walk the ownership, exposure, and risk nodes step by step."),
]

workflow_step = st.session_state.simulation_step
summary_mode = "Preset scenario" if run_preset else "Live headline" if run_live else "Awaiting input"

st.markdown(
    f"""
    <div class="top-statusbar">
        <div class="top-status-item">
            <div class="top-status-label">Input mode</div>
            <div class="top-status-value">{summary_mode}</div>
            <div class="top-status-note">Use the sidebar to start a scenario or analyze a headline.</div>
        </div>
        <div class="top-status-item">
            <div class="top-status-label">Current step</div>
            <div class="top-status-value">{workflow_steps[workflow_step][0]}</div>
            <div class="top-status-note">The page is organized as a guided four-step flow.</div>
        </div>
        <div class="top-status-item">
            <div class="top-status-label">Model status</div>
            <div class="top-status-value">RAG and graph simulation ready</div>
            <div class="top-status-note">{key_status}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

render_section_title("Step-by-step workflow", "Move through the workflow to keep the page readable and focused.")
progress_value = (workflow_step + 1) / len(workflow_steps)
st.progress(progress_value)

step_cols = st.columns(len(workflow_steps))
for idx, (title, description) in enumerate(workflow_steps):
    with step_cols[idx]:
        is_active = idx == workflow_step
        is_complete = idx < workflow_step or (st.session_state.result is not None and idx <= 2)
        tone = "Done" if is_complete else "Current" if is_active else "Pending"
        st.markdown(
            f"""
            <div class="summary-card" style="min-height: 110px;">
                <div class="summary-label">{tone}</div>
                <div class="summary-value">{title}</div>
                <div class="summary-note">{description}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

nav_prev, nav_next, nav_hint = st.columns([1, 1, 4])
with nav_prev:
    if st.button("Previous step", disabled=workflow_step == 0, use_container_width=True):
        st.session_state.simulation_step = max(0, workflow_step - 1)
        st.rerun()
with nav_next:
    if st.button("Next step", disabled=workflow_step >= len(workflow_steps) - 1, use_container_width=True):
        st.session_state.simulation_step = min(len(workflow_steps) - 1, workflow_step + 1)
        st.rerun()
with nav_hint:
    st.markdown(
        f'<div class="summary-card"><div class="summary-label">Step guidance</div><div class="summary-value">{workflow_steps[workflow_step][0]}</div><div class="summary-note">{workflow_steps[workflow_step][1]}</div></div>',
        unsafe_allow_html=True,
    )


# ---------- Base map ----------
def render_flow_map(show_vessels=False, div_id="flowmap", height=420):
    disrupted = st.session_state.result["corridor"] if st.session_state.result else None
    vessels = None
    if show_vessels:
        vessels = get_vessel_positions(st.session_state.vessel_step, disrupted)
    html = flow_map_html(
        REFINERIES, CORRIDORS,
        disrupted_corridor=disrupted, vessels=vessels,
        div_id=div_id, height=height,
    )
    components.html(html, height=height + 20, scrolling=False)


col_map, col_status = st.columns([2, 1])
with col_map:
    render_section_title("Network map", "Refineries and chokepoints are tied together by live supply routes — the active disruption corridor pulses red.")
    render_flow_map(div_id="flowmap_main")
with col_status:
    render_section_title("Corridor status", "Quick operational view of the major sea lanes.")
    for name, c in CORRIDORS.items():
        flag = "Disrupted" if st.session_state.result and st.session_state.result["corridor"] == name else "Normal"
        st.write(f"**{name}** — {c['base_capacity_pct']}% of volume — {flag}")

st.divider()


# ---------- Live RAG + LLM signal extraction ----------
if run_live:
    query = headline.strip() if headline.strip() else preset_query
    with st.spinner("Searching evidence, retrieving relevant snippets, extracting structured signal..."):
        signal, evidence = extract_risk_signal(query)
    st.session_state.last_signal = signal
    st.session_state.last_evidence = evidence

    render_section_title("Geopolitical Risk Intelligence Agent", "Evidence on the left, extracted signal on the right.")
    method = signal.get("_method", "unknown")
    method_label = {
        "groq": "Groq LLM extraction",
        "gemini_fallback": "Gemini fallback",
        "rule_based_fallback": "Rule-based fallback (no LLM key active)",
    }.get(method, method)
    st.caption(f"Extraction method: {method_label}")

    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown("**Retrieved evidence**")
        for e in evidence:
            rel = e.get("relevance", None)
            rel_str = f" (relevance {rel})" if rel is not None else ""
            st.markdown(f"- *[{e['source']}]*{rel_str} {e['text']}")
    with c2:
        st.markdown("**Extracted structured signal**")
        st.json({k: v for k, v in signal.items() if not k.startswith("_")})
    st.divider()


# Apply-signal logic lives outside the button rerun path.
if st.session_state.last_signal is not None:
    sig = st.session_state.last_signal
    if st.button(f"→ Apply live signal to simulation ({sig['corridor']}, {sig['capacity_cut_pct']}% cut)"):
        corridor = sig["corridor"]
        capacity_cut_pct = sig["capacity_cut_pct"]
        G = build_base_graph()
        G_after, orig_cap, reduced_cap = apply_disruption(G, corridor, capacity_cut_pct)
        flow_before, flow_after, shortfall_pct = compute_shortfall(G, G_after)
        ranked, shortfall_bpd = recommend_procurement(corridor, shortfall_pct, grade_needed)
        best = ranked[0] if ranked else None
        spr_plan = spr_drawdown_plan(shortfall_bpd, best["lead_time_days"] if best else 20)
        st.session_state.result = {
            "scenario_name": "Live signal",
            "corridor": corridor,
            "narrative": sig["summary"],
            "capacity_cut_pct": capacity_cut_pct,
            "flow_before": flow_before,
            "flow_after": flow_after,
            "shortfall_pct": shortfall_pct,
            "shortfall_bpd": shortfall_bpd,
            "ranked": ranked,
            "spr_plan": spr_plan,
        }
        st.session_state.last_signal = None
        st.rerun()


# ---------- Preset scenario run ----------
if run_preset:
    scenario = SCENARIOS[scenario_name]
    corridor = scenario["corridor"]
    log_box = st.empty()
    steps = [
        ("Geopolitical Risk Agent", f"Ingesting signal: *{scenario_name}*.  \n{scenario['narrative']}"),
        (
            "Geopolitical Risk Agent",
            f"Classified corridor **{corridor}** → risk **HIGH**, capacity impact **{scenario['capacity_cut_pct']}%**.",
        ),
        ("Knowledge Graph Agent", "Traversing supplier → refinery → corridor → risk relationships..."),
        ("Disruption Scenario Modeller", "Recomputing max-flow across all corridors..."),
        ("Adaptive Procurement Orchestrator", "Ranking grade-compatible alternative suppliers..."),
        ("Strategic Reserve Optimisation Agent", "Modelling SPR drawdown to bridge lead time..."),
    ]
    log_lines = []
    for actor, msg in steps:
        log_lines.append(f"**{actor}:** {msg}")
        log_box.markdown("  \n".join(log_lines))
        time.sleep(0.3)

    G = build_base_graph()
    G_after, orig_cap, reduced_cap = apply_disruption(G, corridor, scenario["capacity_cut_pct"])
    flow_before, flow_after, shortfall_pct = compute_shortfall(G, G_after)
    ranked, shortfall_bpd = recommend_procurement(corridor, shortfall_pct, grade_needed)
    best = ranked[0] if ranked else None
    spr_plan = spr_drawdown_plan(shortfall_bpd, best["lead_time_days"] if best else 20)

    st.session_state.result = {
        "scenario_name": scenario_name,
        "corridor": corridor,
        "narrative": scenario["narrative"],
        "capacity_cut_pct": scenario["capacity_cut_pct"],
        "flow_before": flow_before,
        "flow_after": flow_after,
        "shortfall_pct": shortfall_pct,
        "shortfall_bpd": shortfall_bpd,
        "ranked": ranked,
        "spr_plan": spr_plan,
    }
    st.rerun()


# ---------- Results ----------
res = st.session_state.result
if res:
    render_section_title(f"Scenario: {res['scenario_name']}", res["narrative"])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Corridor capacity cut", f"{res['capacity_cut_pct']}%")
    m2.metric(
        "National import flow",
        f"{res['flow_before']:.0f}% → {res['flow_after']:.0f}%",
        delta=f"-{res['shortfall_pct']:.1f} pts",
    )
    m3.metric("Est. shortfall", f"{res['shortfall_bpd']:,.0f} bpd")
    m4.metric("Response time", "≈ 2 min", delta="-47 days vs manual")

    tabs = st.tabs([
        "Procurement",
        "SPR drawdown",
        "Knowledge graph",
        "Geospatial (simulated AIS)",
        "Network map",
    ])

    with tabs[0]:
        render_section_title("Procurement", "Ranked procurement options with landed cost and lead time.")
        df = pd.DataFrame(res["ranked"]).rename(
            columns={
                "name": "Supplier",
                "corridor": "Corridor",
                "grade": "Grade",
                "spot_price": "Spot $/bbl",
                "freight": "Freight $/bbl",
                "demurrage_premium_usd_bbl": "Delay risk $/bbl",
                "landed_cost_usd_bbl": "Landed cost $/bbl",
                "lead_time_days": "Lead time (days)",
                "grade_compatibility": "Grade fit",
            }
        )
        cols = [
            "Supplier",
            "Corridor",
            "Grade",
            "Grade fit",
            "Spot $/bbl",
            "Freight $/bbl",
            "Delay risk $/bbl",
            "Landed cost $/bbl",
            "Lead time (days)",
        ]
        st.dataframe(df[cols], use_container_width=True, hide_index=True)
        best = res["ranked"][0]
        st.success(
            f"Top pick: **{best['name']}** — ${best['landed_cost_usd_bbl']}/bbl, {best['lead_time_days']} day lead time."
        )

    with tabs[1]:
        render_section_title("SPR drawdown", "How long the reserve can bridge the gap before alternatives arrive.")
        sp = res["spr_plan"]
        c1, c2 = st.columns(2)
        with c1:
            st.metric("SPR barrels available", f"{sp['spr_barrels_available']:,}")
            st.metric("Bridge period needed", f"{sp['bridge_days_needed']} days")
            st.metric("SPR depletion to bridge gap", f"{sp['spr_depletion_pct']}%")
            st.markdown(f"#### {sp['verdict']}")
        with c2:
            fig = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=sp["spr_depletion_pct"],
                    title={"text": "SPR depletion %", "font": {"color": C_TEXT}},
                    number={"font": {"color": C_TEXT}},
                    gauge={
                        "axis": {"range": [0, 100], "tickcolor": C_TEXT},
                        "bgcolor": C_PANEL,
                        "bordercolor": C_LINE,
                        "bar": {
                            "color": (
                                C_RED
                                if sp["spr_depletion_pct"] > 80
                                else C_AMBER
                                if sp["spr_depletion_pct"] > 40
                                else C_TEAL
                            )
                        },
                    },
                )
            )
            fig.update_layout(
                height=260,
                margin=dict(l=10, r=10, t=40, b=10),
                paper_bgcolor=C_BG,
                font=dict(color=C_TEXT, family="IBM Plex Mono, monospace"),
            )
            st.plotly_chart(fig, use_container_width=True)

    with tabs[2]:
        render_section_title(f"Exposure traversal for {res['corridor']}", "Ownership and exposure paths in the knowledge graph.")
        rows, risks = full_exposure_report(st.session_state.kg, res["corridor"])
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.markdown(f"**Known risk factors on this corridor:** {', '.join(risks) if risks else 'none recorded'}")

        graph_step = st.selectbox(
            "Graph view",
            ["Ownership chain", "Exposure chain", "Risk focus", "Full graph"],
            index=1,
        )
        focus_mode = {
            "Ownership chain": "ownership",
            "Exposure chain": "exposure",
            "Risk focus": "risk",
            "Full graph": "full",
        }[graph_step]

        nodes, edges = graph_to_plotly_elements(
            st.session_state.kg,
            highlight_corridor=res["corridor"],
            focus_mode=focus_mode,
        )
        graph_height = 420
        graph_html = pulse_graph_html(
            nodes, edges,
            div_id=f"kgraph_{focus_mode}",
            height=graph_height,
        )
        components.html(graph_html, height=graph_height + 20, scrolling=False)
        st.caption("Amber pulses trace each relationship continuously — ownership, exposure, and risk edges stay visibly active rather than static.")

    with tabs[3]:
        st.caption(
            "Simulated AIS positions for demo purposes. Live tracking needs a paid maritime data feed (e.g. Spire, MarineTraffic)."
        )
        if st.button("Advance simulation step"):
            st.session_state.vessel_step += 1
        render_flow_map(show_vessels=True, div_id="flowmap_vessels")
        vessels = get_vessel_positions(st.session_state.vessel_step, res["corridor"])
        vdf = pd.DataFrame(vessels).rename(columns={"at_risk": "In disrupted corridor"})
        st.dataframe(vdf, use_container_width=True, hide_index=True)

    with tabs[4]:
        render_flow_map(div_id="flowmap_recap")
        st.caption(
            f"Disrupted corridor ({res['corridor']}). Sources normally routed through it: {', '.join(CORRIDOR_SOURCES[res['corridor']])}."
        )
else:
    render_section_title(
        "Ready when you are",
        "Choose a preset scenario or analyze a live headline in the sidebar to run the pipeline.",
    )
    with st.expander("View local news corpus used for RAG retrieval"):
        for c in NEWS_CORPUS:
            st.markdown(f"**[{c['source']}, {c['date']}]** {c['text']}")