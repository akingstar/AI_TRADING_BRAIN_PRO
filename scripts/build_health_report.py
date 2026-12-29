import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

def load(name):
    p = DATA / name
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except Exception:
        return None

def count_items(obj):
    if isinstance(obj, list):
        return len(obj)
    if isinstance(obj, dict):
        for key in ("markets", "assets", "results", "signals", "data"):
            value = obj.get(key)
            if isinstance(value, list):
                return len(value)
        return len(obj)
    return 0

market = load("market.json")
performance = load("performance.json")
history = load("history.json")

market_ok = isinstance(market, (dict, list))
performance_ok = isinstance(performance, (dict, list))
history_ok = isinstance(history, (dict, list))

generated = None
if isinstance(market, dict):
    generated = market.get("generated_at") or market.get("timestamp")

assets = count_items(market)
history_count = count_items(history)
performance_count = count_items(performance)

checks = {
    "market_data": market_ok,
    "performance_data": performance_ok,
    "history_data": history_ok,
    "assets_present": assets > 0,
}

status = "HEALTHY" if all(checks.values()) else "DEGRADED"

report = {
    "schema_version": 1,
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "status": status,
    "checks": checks,
    "metrics": {
        "asset_count": assets,
        "history_records": history_count,
        "performance_records": performance_count,
    },
    "market_generated_at": generated,
    "notes": [
        "Health report reflects files available during this workflow run.",
        "A healthy file check does not guarantee signal accuracy or profitable execution."
    ]
}

DATA.mkdir(parents=True, exist_ok=True)
(DATA / "health.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
