import json, time
from pathlib import Path
from datetime import datetime, timezone

p = Path(__file__).resolve().parents[1] / "data" / "market.json"
data = json.loads(p.read_text())
now = time.time()

def parse_time(value):
    if isinstance(value, (int, float)):
        return float(value) / 1000 if value > 10**12 else float(value)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except Exception:
            return None
    return None

def classify(timestamp, max_age):
    if timestamp is None:
        return {"status": "UNKNOWN", "age_seconds": None}
    age = max(0, int(now - timestamp))
    if age > max_age * 2:
        status = "EXPIRED"
    elif age > max_age:
        status = "STALE"
    else:
        status = "FRESH"
    return {"status": status, "age_seconds": age}

market_time = parse_time(data.get("generated_at"))
market_state = classify(market_time, 1200)

intel = data.get("market_intelligence", {})
intel_time = parse_time(intel.get("generated_at")) if isinstance(intel, dict) else None
intel_state = classify(intel_time or market_time, 1200)

quality = data.get("signal_quality", {})
quality_time = parse_time(quality.get("generated_at")) if isinstance(quality, dict) else None
quality_state = classify(quality_time or market_time, 1200)

overall = "FRESH"
states = [market_state["status"], intel_state["status"], quality_state["status"]]
if "UNKNOWN" in states:
    overall = "UNKNOWN"
elif "EXPIRED" in states:
    overall = "EXPIRED"
elif "STALE" in states:
    overall = "STALE"

guard = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "overall_status": overall,
    "new_signal_allowed": overall == "FRESH",
    "components": {
        "market_data": market_state,
        "market_intelligence": intel_state,
        "signal_quality": quality_state
    },
    "policy": {
        "fresh_limit_seconds": 1200,
        "stale_after_seconds": 1200,
        "expired_after_seconds": 2400,
        "unknown_data_blocks_new_signal": True
    },
    "message": (
        "Data freshness acceptable."
        if overall == "FRESH"
        else "Do not treat signals as actionable until fresh data is available."
    )
}

data["signal_freshness_guard"] = guard
p.write_text(json.dumps(data, indent=2))
print("Signal freshness guard:", overall)
