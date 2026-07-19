"""
Knowledge graph over supplier -> refinery -> corridor -> risk relationships.
Uses NetworkX as a lightweight in-memory graph store (no separate DB server needed
for the demo). Swapping to Neo4j later only means replacing build_kg()/query
functions with Cypher calls -- the triples in data.KG_TRIPLES map directly to
Cypher MERGE statements.
"""
import networkx as nx
from data import KG_TRIPLES


def build_kg():
    G = nx.MultiDiGraph()
    for src, rel, dst in KG_TRIPLES:
        G.add_node(src)
        G.add_node(dst)
        G.add_edge(src, dst, relation=rel)
    return G


def exposed_refineries(G, corridor):
    """Which refineries are exposed if this corridor is disrupted?
    Traverses SUPPLIED_BY edges backwards from the corridor."""
    exposed = []
    for u, v, data in G.edges(data=True):
        if data.get("relation") == "SUPPLIED_BY" and v == corridor:
            exposed.append(u)
    return exposed


def owning_company(G, refinery):
    for u, v, data in G.edges(data=True):
        if data.get("relation") == "OWNS" and v == refinery:
            return u
    return None


def corridor_risks(G, corridor):
    risks = []
    for u, v, data in G.edges(data=True):
        if data.get("relation") == "EXPOSED_TO" and u == corridor:
            risks.append(v)
    return risks


def full_exposure_report(G, corridor):
    """One-shot traversal: corridor -> refineries -> owning companies -> known risk factors."""
    refineries = exposed_refineries(G, corridor)
    rows = []
    for r in refineries:
        rows.append({
            "refinery": r,
            "owner": owning_company(G, r) or "unknown",
            "corridor": corridor,
        })
    return rows, corridor_risks(G, corridor)


def graph_to_plotly_elements(G, highlight_corridor=None, focus_mode="full"):
    """Returns node positions + edges for a plotly network visualization.

    focus_mode controls which node family gets visual emphasis:
    full, ownership, exposure, or risk.
    """
    pos = nx.spring_layout(G, seed=42, k=0.9)

    node_roles = {n: "entity" for n in G.nodes()}
    for u, v, data in G.edges(data=True):
        relation = data.get("relation")
        if relation == "OWNS":
            node_roles[u] = "supplier"
            node_roles[v] = "refinery"
        elif relation == "SUPPLIED_BY":
            node_roles[u] = "refinery"
            node_roles[v] = "corridor"
        elif relation == "EXPOSED_TO":
            node_roles[u] = "corridor"
            node_roles[v] = "risk"

    role_palette = {
        "supplier": "#4e79a7",
        "refinery": "#f28e2b",
        "corridor": "#d62728",
        "risk": "#8c564b",
        "entity": "#7f7f7f",
    }
    focus_map = {
        "full": {"supplier", "refinery", "corridor", "risk"},
        "ownership": {"supplier", "refinery"},
        "exposure": {"refinery", "corridor"},
        "risk": {"corridor", "risk"},
    }
    focused_roles = focus_map.get(focus_mode, focus_map["full"])

    connected_to_corridor = set()
    if highlight_corridor and highlight_corridor in G:
        connected_to_corridor.add(highlight_corridor)
        for u, v, data in G.edges(data=True):
            relation = data.get("relation")
            if relation == "SUPPLIED_BY" and v == highlight_corridor:
                connected_to_corridor.add(u)
            elif relation == "EXPOSED_TO" and u == highlight_corridor:
                connected_to_corridor.add(v)

    nodes = []
    for n in G.nodes():
        node_type = node_roles.get(n, "entity")
        emphasized = node_type in focused_roles or n in connected_to_corridor
        nodes.append({
            "id": n,
            "x": pos[n][0],
            "y": pos[n][1],
            "type": node_type,
            "label": n,
            "highlighted": n == highlight_corridor,
            "accented": emphasized,
            "color": role_palette.get(node_type, role_palette["entity"]),
            "size": 18 if n == highlight_corridor else 14 if emphasized else 10,
            "opacity": 1.0 if emphasized else 0.45,
            "hover": f"{n}<br>Type: {node_type.title()}",
        })

    edges = []
    for u, v, data in G.edges(data=True):
        edges.append({"source": u, "target": v, "relation": data.get("relation"),
                       "x0": pos[u][0], "y0": pos[u][1], "x1": pos[v][0], "y1": pos[v][1]})
    return nodes, edges
