"""
Mock but realistic dataset for India's crude oil supply network.
Numbers are illustrative/approximate — good enough for a demo, not for trading decisions.
"""

# --- Refineries (demand nodes) ---
REFINERIES = {
    "Jamnagar": {"lat": 22.34, "lon": 69.86, "capacity_bpd": 1240000, "state": "Gujarat"},
    "Paradip":  {"lat": 20.31, "lon": 86.61, "capacity_bpd": 300000,  "state": "Odisha"},
    "Vadinar":  {"lat": 22.47, "lon": 69.65, "capacity_bpd": 274000,  "state": "Gujarat"},
    "Mangalore":{"lat": 12.87, "lon": 74.84, "capacity_bpd": 300000,  "state": "Karnataka"},
    "Chennai":  {"lat": 13.08, "lon": 80.27, "capacity_bpd": 210000,  "state": "Tamil Nadu"},
}

# --- Sea lane / chokepoint corridors (edges with capacity) ---
# capacity_pct = % of India's crude import volume that normally transits this corridor
CORRIDORS = {
    "Strait of Hormuz":  {"lat": 26.57, "lon": 56.25, "base_capacity_pct": 45, "normal_transit_days": 9},
    "Bab-el-Mandeb/Red Sea": {"lat": 12.58, "lon": 43.32, "base_capacity_pct": 15, "normal_transit_days": 14},
    "Cape of Good Hope": {"lat": -34.35, "lon": 18.47, "base_capacity_pct": 8,  "normal_transit_days": 24},
    "Malacca Strait":    {"lat": 2.85,  "lon": 101.35, "base_capacity_pct": 6,  "normal_transit_days": 11},
    "Atlantic (US Gulf)": {"lat": 25.0, "lon": -70.0,  "base_capacity_pct": 26, "normal_transit_days": 21},
}

# --- Source regions feeding each corridor ---
CORRIDOR_SOURCES = {
    "Strait of Hormuz": ["Saudi Arabia", "Iraq", "UAE", "Kuwait"],
    "Bab-el-Mandeb/Red Sea": ["Russia (via Suez)", "Nigeria"],
    "Cape of Good Hope": ["Nigeria", "Angola"],
    "Malacca Strait": ["Malaysia", "Indonesia"],
    "Atlantic (US Gulf)": ["USA", "Guyana", "Brazil"],
}

# --- Alternative suppliers for procurement re-routing ---
# spot_price_usd_bbl, freight_usd_bbl (to India), grade compatibility, typical lead time (days)
ALT_SUPPLIERS = [
    {"name": "Saudi Arabia (Arab Light)", "corridor": "Strait of Hormuz", "grade": "sweet", "spot_price": 82, "freight": 2.5, "lead_time_days": 12},
    {"name": "Iraq (Basra Light)", "corridor": "Strait of Hormuz", "grade": "medium", "spot_price": 80, "freight": 2.6, "lead_time_days": 12},
    {"name": "UAE (Murban)", "corridor": "Strait of Hormuz", "grade": "sweet", "spot_price": 83, "freight": 2.4, "lead_time_days": 10},
    {"name": "Russia (Urals, via Suez)", "corridor": "Bab-el-Mandeb/Red Sea", "grade": "medium", "spot_price": 71, "freight": 5.5, "lead_time_days": 21},
    {"name": "USA (WTI Midland)", "corridor": "Atlantic (US Gulf)", "grade": "sweet", "spot_price": 84, "freight": 4.8, "lead_time_days": 24},
    {"name": "Guyana (Liza)", "corridor": "Atlantic (US Gulf)", "grade": "medium", "spot_price": 81, "freight": 5.0, "lead_time_days": 26},
    {"name": "Nigeria (Bonny Light)", "corridor": "Cape of Good Hope", "grade": "sweet", "spot_price": 85, "freight": 4.2, "lead_time_days": 20},
    {"name": "Brazil (Tupi)", "corridor": "Atlantic (US Gulf)", "grade": "medium", "spot_price": 80, "freight": 5.3, "lead_time_days": 27},
]

# --- Preset disruption scenarios judges can trigger ---
SCENARIOS = {
    "Hormuz Partial Closure (Iran Standoff)": {
        "corridor": "Strait of Hormuz",
        "capacity_cut_pct": 50,
        "narrative": "Escalating US-Iran tensions in the Persian Gulf; Iran threatens to mine shipping "
                     "lanes near the Strait. Tanker war-risk insurance premiums spike 300%.",
    },
    "Red Sea / Houthi Escalation": {
        "corridor": "Bab-el-Mandeb/Red Sea",
        "capacity_cut_pct": 80,
        "narrative": "Houthi forces intensify attacks on commercial tankers transiting Bab-el-Mandeb. "
                     "Major carriers suspend Red Sea transits, rerouting via Cape of Good Hope.",
    },
    "OPEC+ Emergency Production Cut": {
        "corridor": "Strait of Hormuz",
        "capacity_cut_pct": 20,
        "narrative": "OPEC+ announces a surprise 2M bpd output cut to defend prices, tightening "
                     "spot availability from Gulf producers.",
    },
    "Malacca Strait Congestion": {
        "corridor": "Malacca Strait",
        "capacity_cut_pct": 40,
        "narrative": "A grounded vessel and severe weather cause multi-day congestion in the Malacca "
                     "Strait, delaying Southeast Asian crude and product cargoes.",
    },
}

# India's Strategic Petroleum Reserve
SPR = {
    "total_capacity_mmbbl": 39.1,      # million barrels (approx, ISPRL sites)
    "current_fill_pct": 70,
    "national_daily_consumption_bpd": 5100000,
}

# --- Local news/report corpus for RAG retrieval (fallback when no live search API key) ---
# Each entry: a snippet + a source label. In production these would be pulled live via
# Tavily search; this curated set lets the RAG + LLM pipeline run fully offline for a demo.
NEWS_CORPUS = [
    {"source": "Reuters", "date": "2026-06-02",
     "text": "Iran's Revolutionary Guard conducted naval exercises near the Strait of Hormuz this week, "
             "raising tanker war-risk insurance premiums by an estimated 300% for vessels transiting the strait. "
             "Several major shipping lines have paused new bookings through the corridor pending clarity."},
    {"source": "Bloomberg", "date": "2026-05-28",
     "text": "US Treasury announced fresh sanctions targeting Iranian crude exports, tightening the pool of "
             "buyers willing to accept Iranian-origin cargoes and pushing more regional volume through "
             "Saudi and UAE loading terminals near the Hormuz chokepoint."},
    {"source": "Lloyd's List", "date": "2026-06-10",
     "text": "Houthi forces claimed responsibility for a missile strike on a commercial tanker in the "
             "southern Red Sea, the third such incident this month. Maersk and CMA CGM have both extended "
             "their suspension of Red Sea transits, rerouting via the Cape of Good Hope."},
    {"source": "Platts", "date": "2026-06-15",
     "text": "OPEC+ delegates signaled a possible emergency production adjustment at the group's next meeting, "
             "citing oversupply concerns, though several Gulf producers have privately flagged Hormuz security "
             "costs as a factor in near-term export planning."},
    {"source": "Splash247", "date": "2026-06-08",
     "text": "Congestion at the Malacca Strait worsened after a bulk carrier ran aground near Singapore, "
             "adding an estimated two to four days of delay for vessels queuing through the strait during "
             "the ongoing salvage operation."},
    {"source": "The Hindu", "date": "2026-06-05",
     "text": "India's oil ministry said refiners have been directed to review contingency sourcing plans "
             "given elevated risk in the Persian Gulf, with officials noting the Strategic Petroleum Reserve "
             "sites at Mangalore, Visakhapatnam and Padur remain at healthy fill levels."},
]

# --- Simulated AIS vessel tracking data (clearly a simulation, not live satellite feed) ---
# Each vessel has a route (waypoints) it cycles along; position is computed from a time step.
VESSELS = [
    {"id": "IMO9412345", "name": "Gulf Voyager", "type": "VLCC", "corridor": "Strait of Hormuz",
     "route": [(26.2, 51.5), (26.57, 56.25), (24.5, 58.5), (20.0, 63.0), (15.0, 68.0)]},
    {"id": "IMO9456781", "name": "Arabian Pearl", "type": "Suezmax", "corridor": "Strait of Hormuz",
     "route": [(25.0, 52.0), (26.57, 56.25), (23.0, 59.0), (18.0, 64.0), (13.0, 69.0)]},
    {"id": "IMO9478234", "name": "Red Sea Trader", "type": "Aframax", "corridor": "Bab-el-Mandeb/Red Sea",
     "route": [(15.5, 41.0), (12.58, 43.32), (10.0, 46.0), (6.0, 49.0)]},
    {"id": "IMO9491122", "name": "Nile Carrier", "type": "VLCC", "corridor": "Bab-el-Mandeb/Red Sea",
     "route": [(16.0, 40.5), (12.58, 43.32), (9.0, 45.5), (5.0, 48.5)]},
    {"id": "IMO9503311", "name": "Cape Horizon", "type": "VLCC", "corridor": "Cape of Good Hope",
     "route": [(-33.9, 18.0), (-34.35, 18.47), (-30.0, 25.0), (-20.0, 40.0)]},
    {"id": "IMO9520044", "name": "Gulf Coast Runner", "type": "VLCC", "corridor": "Atlantic (US Gulf)",
     "route": [(29.0, -90.0), (25.0, -70.0), (15.0, -40.0), (5.0, -10.0), (2.0, 40.0)]},
]

# --- Knowledge graph triples: Supplier -> OWNS -> Refinery -> SUPPLIED_BY -> Corridor -> EXPOSED_TO -> Risk ---
KG_TRIPLES = [
    ("Reliance Industries", "OWNS", "Jamnagar"),
    ("Nayara Energy", "OWNS", "Vadinar"),
    ("IOCL", "OWNS", "Paradip"),
    ("MRPL", "OWNS", "Mangalore"),
    ("CPCL", "OWNS", "Chennai"),
    ("Jamnagar", "SUPPLIED_BY", "Strait of Hormuz"),
    ("Vadinar", "SUPPLIED_BY", "Strait of Hormuz"),
    ("Paradip", "SUPPLIED_BY", "Bab-el-Mandeb/Red Sea"),
    ("Mangalore", "SUPPLIED_BY", "Malacca Strait"),
    ("Chennai", "SUPPLIED_BY", "Malacca Strait"),
    ("Jamnagar", "SUPPLIED_BY", "Atlantic (US Gulf)"),
    ("Paradip", "SUPPLIED_BY", "Atlantic (US Gulf)"),
    ("Strait of Hormuz", "EXPOSED_TO", "Iran-US tension"),
    ("Strait of Hormuz", "EXPOSED_TO", "OPEC+ policy risk"),
    ("Bab-el-Mandeb/Red Sea", "EXPOSED_TO", "Houthi attacks"),
    ("Malacca Strait", "EXPOSED_TO", "Vessel congestion"),
    ("Atlantic (US Gulf)", "EXPOSED_TO", "Hurricane season"),
]
