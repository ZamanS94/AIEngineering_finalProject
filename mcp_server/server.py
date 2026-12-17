# mcp server for tools
import json, csv, re
from pathlib import Path
from datetime import datetime
from fastmcp import FastMCP
from ddgs import DDGS

DATA = Path(__file__).parent / "data"
mcp = FastMCP("ran-data")

SOURCES = {
    "l1_state": "kpi/l1_state.json",
    "l2_state": "kpi/l2_state.json",
    "l1_timeseries": "kpi/l1_phy_timeseries.csv",
    "l2_timeseries": "kpi/l2_timeseries.csv",
}
HISTORY = {"physical", "cloud", "power", "resource"}
INTENT_RE = re.compile(r"^intent-\d{8}-\d{6}$")


def _norm(agent: str) -> str:
    a = (agent or "").strip().lower()
    for prefix in ("l1_", "l2_"):
        if a.startswith(prefix):
            a = a[len(prefix):]
    for suffix in ("_config_agent", "_agent"):
        if a.endswith(suffix):
            a = a[: -len(suffix)]
    return a


def _known_cells():
    cells = set()
    for src, key in (("l1_state", "phy_config"), ("l2_state", "power_config")):
        d = json.loads((DATA / SOURCES[src]).read_text())
        cells |= set(d.get(key, {}))
    return cells


@mcp.tool()
def new_intent_id() -> str:
    """Create a unique intent ID."""
    return "intent-" + datetime.now().strftime("%Y%m%d-%H%M%S")


@mcp.tool()
def kpi_query(source: str, cell_id: str = "") -> dict:
    """Read KPI data. source: l1_state, l2_state, l1_timeseries or l2_timeseries.
    Optional cell_id (format cell-001) filters to one cell."""
    if source not in SOURCES:
        return {"error": f"unknown source, use one of {list(SOURCES)}"}
    if cell_id and cell_id not in _known_cells():
        return {"error": f"unknown cell_id {cell_id}; use one of {sorted(_known_cells())}"}
    path = DATA / SOURCES[source]
    if path.suffix == ".json":
        d = json.loads(path.read_text())
        if cell_id:
            d = {k: ({cell_id: v[cell_id]} if isinstance(v, dict) and cell_id in v else v)
                 for k, v in d.items()}
        return d
    with open(path, newline="") as f:
        rows = [r for r in csv.DictReader(f) if not cell_id or r["cell_id"] == cell_id]
    return {"rows": rows}


@mcp.tool()
def history_read(agent: str) -> dict:
    """Read this agent's past decisions. agent: physical, cloud, power or resource."""
    agent = _norm(agent)
    if agent not in HISTORY:
        return {"error": f"unknown agent; use one of {sorted(HISTORY)}"}
    p = DATA / "history" / f"{agent}.json"
    if not p.exists():
        return {"history": []}
    return {"history": json.loads(p.read_text())}


def _rng(ch, key, lo, hi, errs):
    v = ch.get(key)
    if v is not None and not lo <= v <= hi:
        errs.append(f"{key} must be {lo} to {hi}")


def check_limits(agent, ch):
    errs = []
    if agent == "power":
        _rng(ch, "total_tx_power_dbm", 34, 46, errs)
        _rng(ch, "ssb_block_power_dbm", -60, 50, errs)
    elif agent == "physical":
        _rng(ch, "phy_trace_export_mbps", 0, 80, errs)
        if ch.get("ssb_period_ms") not in (None, 5, 10, 20):
            errs.append("ssb_period_ms must be 5, 10 or 20")
    elif agent == "resource":
        sl = ch.get("slices", {})
        if sl.get("URLLC", {}).get("min_prb_pct", 10) < 10:
            errs.append("URLLC min_prb_pct must be at least 10")
        if sum(v.get("min_prb_pct", 0) for v in sl.values()) > 100:
            errs.append("slice min_prb_pct must add up to 100 or less")
        _rng(ch, "target_prb_util_pct", 40, 85, errs)
    elif agent == "cloud":
        routes = {r["id"]: r for r in json.loads(
            (DATA / SOURCES["l1_state"]).read_text())["cloud_config"]["routes"]}
        for s in ch.get("streams", []):
            if routes.get(s.get("route"), {}).get("loss_pct", 0) > 0.2:
                errs.append(f"route {s['route']} loss is above 0.2%")
            if not s.get("fallback_target"):
                errs.append(f"stream {s.get('stream')} needs a fallback_target")
    return errs


@mcp.tool()
def write_decision(intent_id: str, agent: str, decision_json: str) -> dict:
    """Save the final decision. agent: physical, cloud, power or resource.
    decision_json: {"cell_id", "changes": {...}, "rationale"}.
    Returns errors if a limit is broken; fix and call again."""
    agent = _norm(agent)
    if agent not in HISTORY:
        return {"saved": False, "errors": [f"unknown agent; use one of {sorted(HISTORY)}"]}
    if not INTENT_RE.match(intent_id or ""):
        return {"saved": False, "errors": ["intent_id must look like intent-YYYYMMDD-HHMMSS"]}
    try:
        d = json.loads(decision_json) if isinstance(decision_json, str) else decision_json
    except json.JSONDecodeError as e:
        return {"saved": False, "errors": [f"bad JSON: {e}"]}
    if not isinstance(d, dict):
        return {"saved": False, "errors": ["decision_json must be a JSON object"]}
    cell = d.get("cell_id")
    if agent != "cloud" and cell not in _known_cells():
        return {"saved": False,
                "errors": [f"unknown cell_id {cell}; use one of {sorted(_known_cells())}"]}
    try:
        errs = check_limits(agent, d.get("changes", {}))
    except Exception as e:
        return {"saved": False, "errors": [f"check failed: {type(e).__name__}: {e}"]}
    if errs:
        return {"saved": False, "errors": errs}

    d["intent_id"], d["agent"] = intent_id, agent
    d["saved_at"] = datetime.now().isoformat(timespec="seconds")
    out = DATA / "decisions"
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{intent_id}_{agent}.json"
    p.write_text(json.dumps(d, indent=2))
    return {"saved": True, "file": str(p)}


@mcp.tool()
def web_search(query: str) -> dict:
    """Search the web. Returns the top results (title, url, snippet)."""
    try:
        results = DDGS().text(query, max_results=4)
        return {"results": [
            {"title": r.get("title"), "url": r.get("href"), "snippet": r.get("body")}
            for r in results
        ]}
    except Exception as e:
        return {"error": f"search failed: {e}"}


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8080)   # endpoint: /mcp