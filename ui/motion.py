from __future__ import annotations

import math

# Palette mirrors ui/theme.py, kept local so this module has no import-time
# dependency on the rest of the app.
C_BG = "#0a0e17"
C_PANEL = "#111826"
C_LINE = "#232d40"
C_TEXT = "#e7ecf4"
C_AMBER = "#f2a341"
C_TEAL = "#38d6ab"
C_RED = "#ef5a5a"
C_BLUE = "#5fa8f5"


def _arc(lon0, lat0, lon1, lat1, n=28, curvature=0.18):
    """Interpolate a gently bowed path between two points so routes read as
    shipping lanes rather than ruler-straight ties."""
    lons = [lon0 + (lon1 - lon0) * (i / (n - 1)) for i in range(n)]
    lats = [lat0 + (lat1 - lat0) * (i / (n - 1)) for i in range(n)]
    dx, dy = lon1 - lon0, lat1 - lat0
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return lons, lats
    px, py = -dy / dist, dx / dist
    for i in range(n):
        t = i / (n - 1)
        bulge = math.sin(math.pi * t) * dist * curvature
        lons[i] += px * bulge
        lats[i] += py * bulge
    return lons, lats


def _autoplay_script(div_id: str, frame_names: list, frame_ms: int) -> str:
    names_js = "[" + ",".join(f'"{n}"' for n in frame_names) + "]"
    return f"""
    <script>
    (function() {{
        function start(tries) {{
            var gd = document.getElementById("{div_id}");
            if (!gd || !gd.data) {{
                if (tries < 40) {{ setTimeout(function() {{ start(tries + 1); }}, 100); }}
                return;
            }}
            var names = {names_js};
            var i = 0;
            setInterval(function() {{
                Plotly.animate(gd, [names[i]], {{
                    frame: {{duration: {frame_ms}, redraw: true}},
                    transition: {{duration: 0}},
                    mode: "immediate"
                }});
                i = (i + 1) % names.length;
            }}, {frame_ms});
        }}
        start(0);
    }})();
    </script>
    """


def flow_map_html(
    refineries: dict,
    corridors: dict,
    disrupted_corridor: str | None = None,
    vessels: list | None = None,
    n_frames: int = 30,
    frame_ms: int = 70,
    div_id: str = "flowmap",
    height: int = 420,
) -> str:
    """A self-animating supply map: refineries and chokepoints tied together
    by faint route arcs, with small pulses of light continuously flowing
    along every route, plus a breathing halo on the disrupted corridor."""
    import plotly.graph_objects as go

    arcs = []
    for cname, c in corridors.items():
        color = C_RED if cname == disrupted_corridor else C_TEAL
        for rname, r in refineries.items():
            lons, lats = _arc(c["lon"], c["lat"], r["lon"], r["lat"])
            arcs.append({"lons": lons, "lats": lats, "color": color})

    fig = go.Figure()

    for a in arcs:
        fig.add_trace(go.Scattergeo(
            lon=a["lons"], lat=a["lats"], mode="lines",
            line=dict(width=1, color=a["color"]), opacity=0.22,
            hoverinfo="skip", showlegend=False,
        ))

    fig.add_trace(go.Scattergeo(
        lon=[r["lon"] for r in refineries.values()],
        lat=[r["lat"] for r in refineries.values()],
        text=[f"{n} refinery<br>{r['capacity_bpd']:,} bpd" for n, r in refineries.items()],
        mode="markers",
        marker=dict(size=10, color=C_BLUE, symbol="square", line=dict(width=1, color=C_BG)),
        hoverinfo="text", showlegend=False,
    ))

    fig.add_trace(go.Scattergeo(
        lon=[c["lon"] for c in corridors.values()],
        lat=[c["lat"] for c in corridors.values()],
        text=[f"{n}<br>{c['base_capacity_pct']}% of import volume" for n, c in corridors.items()],
        mode="markers",
        marker=dict(
            size=[22 if n == disrupted_corridor else 16 for n in corridors],
            color=[C_RED if n == disrupted_corridor else C_TEAL for n in corridors],
            symbol="triangle-up", line=dict(width=1, color=C_BG),
        ),
        hoverinfo="text", showlegend=False,
    ))

    halo_idx = None
    if disrupted_corridor and disrupted_corridor in corridors:
        c = corridors[disrupted_corridor]
        fig.add_trace(go.Scattergeo(
            lon=[c["lon"]], lat=[c["lat"]], mode="markers",
            marker=dict(size=24, color=C_RED, symbol="circle", opacity=0.25, line=dict(width=0)),
            hoverinfo="skip", showlegend=False,
        ))
        halo_idx = len(fig.data) - 1

    n_arcs = len(arcs)
    fig.add_trace(go.Scattergeo(
        lon=[a["lons"][0] for a in arcs], lat=[a["lats"][0] for a in arcs],
        mode="markers",
        marker=dict(size=6, color=[a["color"] for a in arcs], symbol="circle",
                    line=dict(width=1, color="#ffffff")),
        hoverinfo="skip", showlegend=False,
    ))
    pulse_idx = len(fig.data) - 1

    if vessels:
        vcolor = [C_RED if v["at_risk"] else C_AMBER for v in vessels]
        fig.add_trace(go.Scattergeo(
            lon=[v["lon"] for v in vessels], lat=[v["lat"] for v in vessels],
            text=[f"{v['name']} ({v['type']})<br>{v['corridor']}" for v in vessels],
            mode="markers", marker=dict(size=8, color=vcolor, symbol="circle"),
            hoverinfo="text", showlegend=False,
        ))

    n_pts = len(arcs[0]["lons"]) if arcs else 1
    frames = []
    for f in range(n_frames):
        lons, lats = [], []
        for i, a in enumerate(arcs):
            phase = ((f / n_frames) + (i / max(n_arcs, 1))) % 1.0
            idx = int(phase * (n_pts - 1))
            lons.append(a["lons"][idx])
            lats.append(a["lats"][idx])
        frame_data = [dict(type="scattergeo", lon=lons, lat=lats)]
        traces = [pulse_idx]
        if halo_idx is not None:
            size = 22 + 10 * abs(math.sin(2 * math.pi * f / n_frames))
            frame_data.append(dict(type="scattergeo", marker=dict(size=size)))
            traces.append(halo_idx)
        frames.append(go.Frame(data=frame_data, traces=traces, name=str(f)))
    fig.frames = frames

    fig.update_geos(
        projection_type="natural earth",
        showland=True, landcolor=C_PANEL,
        showocean=True, oceancolor=C_BG,
        showcountries=True, countrycolor=C_LINE, coastlinecolor=C_LINE,
        bgcolor=C_BG,
    )
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor=C_BG, plot_bgcolor=C_BG,
        font=dict(color=C_TEXT, family="IBM Plex Mono, monospace"),
        showlegend=False,
    )

    html = fig.to_html(
        full_html=False, include_plotlyjs="cdn", div_id=div_id,
        config={"displaylogo": False, "responsive": True},
    )
    return html + _autoplay_script(div_id, [fr.name for fr in frames], frame_ms)


def pulse_graph_html(
    nodes: list,
    edges: list,
    n_frames: int = 30,
    frame_ms: int = 90,
    div_id: str = "kgraph",
    height: int = 420,
) -> str:
    """Same idea for the knowledge graph: static edges plus a small amber
    pulse continuously traveling along every relationship, so the graph
    reads as active traversal rather than a fixed diagram."""
    import plotly.graph_objects as go

    fig = go.Figure()

    for e in edges:
        fig.add_trace(go.Scatter(
            x=[e["x0"], e["x1"]], y=[e["y0"], e["y1"]], mode="lines",
            line=dict(width=1, color=C_LINE), hoverinfo="none", showlegend=False,
        ))
    n_edges = len(edges)

    fig.add_trace(go.Scatter(
        x=[n["x"] for n in nodes], y=[n["y"] for n in nodes],
        mode="markers+text",
        text=[n["label"] for n in nodes], textposition="top center",
        textfont=dict(color=C_TEXT),
        hovertext=[n["hover"] for n in nodes], hovertemplate="%{hovertext}<extra></extra>",
        marker=dict(size=[n["size"] for n in nodes], color=[n["color"] for n in nodes],
                    line=dict(width=1, color=C_BG)),
        showlegend=False,
    ))

    fig.add_trace(go.Scatter(
        x=[e["x0"] for e in edges], y=[e["y0"] for e in edges], mode="markers",
        marker=dict(size=7, color=C_AMBER, line=dict(width=1, color="#ffffff")),
        hoverinfo="skip", showlegend=False,
    ))
    pulse_idx = len(fig.data) - 1

    frames = []
    for f in range(n_frames):
        xs, ys = [], []
        for i, e in enumerate(edges):
            phase = ((f / n_frames) + (i / max(n_edges, 1))) % 1.0
            xs.append(e["x0"] + (e["x1"] - e["x0"]) * phase)
            ys.append(e["y0"] + (e["y1"] - e["y0"]) * phase)
        frames.append(go.Frame(data=[dict(x=xs, y=ys)], traces=[pulse_idx], name=str(f)))
    fig.frames = frames

    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        paper_bgcolor=C_BG, plot_bgcolor=C_BG,
        font=dict(color=C_TEXT, family="IBM Plex Mono, monospace"),
        showlegend=False,
    )

    html = fig.to_html(
        full_html=False, include_plotlyjs="cdn", div_id=div_id,
        config={"displaylogo": False, "responsive": True},
    )
    return html + _autoplay_script(div_id, [fr.name for fr in frames], frame_ms)
