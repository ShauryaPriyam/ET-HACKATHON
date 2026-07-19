"""
Deterministic simulation engine.
The 'agents' in app.py are thin orchestration wrappers around these pure functions —
this keeps the math auditable and testable, with LLM/rules only steering *which*
function runs and how results are narrated.
"""
import networkx as nx
from data import REFINERIES, CORRIDORS, CORRIDOR_SOURCES, ALT_SUPPLIERS, SPR


def build_base_graph():
    """Builds a bipartite-ish flow graph: SOURCE -> corridor -> India(sink)."""
    G = nx.DiGraph()
    G.add_node("SOURCE")
    G.add_node("INDIA")

    total_capacity = sum(c["base_capacity_pct"] for c in CORRIDORS.values())
    for name, c in CORRIDORS.items():
        G.add_node(name)
        # source -> corridor, capacity in "units" (pct of import volume)
        G.add_edge("SOURCE", name, capacity=c["base_capacity_pct"])
        # corridor -> India, same capacity (bottleneck is the corridor itself)
        G.add_edge(name, "INDIA", capacity=c["base_capacity_pct"])
    return G


def apply_disruption(G, corridor, capacity_cut_pct):
    """Returns a new graph with the given corridor's capacity reduced."""
    G2 = G.copy()
    original = CORRIDORS[corridor]["base_capacity_pct"]
    reduced = original * (1 - capacity_cut_pct / 100)
    G2["SOURCE"][corridor]["capacity"] = reduced
    G2[corridor]["INDIA"]["capacity"] = reduced
    return G2, original, reduced


def compute_shortfall(G_before, G_after):
    """Max-flow before vs after -> shortfall as % of total import capacity."""
    flow_before = nx.maximum_flow_value(G_before, "SOURCE", "INDIA", capacity="capacity")
    flow_after = nx.maximum_flow_value(G_after, "SOURCE", "INDIA", capacity="capacity")
    shortfall_pct = flow_before - flow_after
    return flow_before, flow_after, shortfall_pct


def national_bpd(pct_of_total):
    """Convert a % of import capacity into approximate barrels/day, using India's
    total daily consumption as the reference base (rough, illustrative)."""
    return SPR["national_daily_consumption_bpd"] * (pct_of_total / 100)


def recommend_procurement(disrupted_corridor, shortfall_pct, refinery_grade_needed="sweet"):
    """
    Rank alternative suppliers NOT dependent on the disrupted corridor.
    Landed cost = spot_price + freight + a demurrage/delay premium proportional to lead time.
    """
    candidates = [s for s in ALT_SUPPLIERS if s["corridor"] != disrupted_corridor]

    ranked = []
    for s in candidates:
        demurrage_premium = round(s["lead_time_days"] * 0.15, 2)  # $/bbl, longer lead = more risk premium
        landed_cost = round(s["spot_price"] + s["freight"] + demurrage_premium, 2)
        grade_match = "✅ match" if s["grade"] in ("sweet", refinery_grade_needed) else "⚠️ needs blending"
        ranked.append({
            **s,
            "demurrage_premium_usd_bbl": demurrage_premium,
            "landed_cost_usd_bbl": landed_cost,
            "grade_compatibility": grade_match,
        })

    ranked.sort(key=lambda x: x["landed_cost_usd_bbl"])

    shortfall_bpd = national_bpd(shortfall_pct)
    return ranked, shortfall_bpd


def spr_drawdown_plan(shortfall_bpd, alt_lead_time_days):
    """
    How many days of SPR drawdown are needed to bridge the gap until
    alternative-sourced cargoes arrive.
    """
    spr_barrels = SPR["total_capacity_mmbbl"] * 1_000_000 * (SPR["current_fill_pct"] / 100)
    days_of_cover_at_full_shortfall = spr_barrels / shortfall_bpd if shortfall_bpd > 0 else float("inf")

    bridge_days = alt_lead_time_days
    barrels_needed_to_bridge = shortfall_bpd * bridge_days
    spr_depletion_pct = min(100, round((barrels_needed_to_bridge / spr_barrels) * 100, 1))

    return {
        "spr_barrels_available": round(spr_barrels),
        "days_of_full_cover": round(days_of_cover_at_full_shortfall, 1),
        "bridge_days_needed": bridge_days,
        "barrels_needed_to_bridge": round(barrels_needed_to_bridge),
        "spr_depletion_pct": spr_depletion_pct,
        "verdict": (
            "🟢 SPR comfortably bridges the gap"
            if spr_depletion_pct < 40
            else "🟡 SPR bridges the gap but drawdown is significant"
            if spr_depletion_pct < 80
            else "🔴 SPR alone is insufficient — demand-side measures required"
        ),
    }
