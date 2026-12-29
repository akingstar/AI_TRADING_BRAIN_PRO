import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
HISTORY = DATA / "outcome_history.json"
MARKET = DATA / "market.json"

def read(p):
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}

history = read(HISTORY)
market = read(MARKET)
records = history.get("records", [])
completed = [
    x for x in records
    if isinstance(x, dict) and x.get("status") == "EVALUATED"
    and x.get("outcome") in ("WIN", "LOSS", "DRAW")
]

groups = {}
for x in completed:
    key = (
        str(x.get("timeframe", "UNKNOWN")),
        str(x.get("grade", "UNKNOWN")),
        str(x.get("direction", "UNKNOWN"))
    )
    groups.setdefault(key, []).append(x)

profiles = {}
for key, rows in groups.items():
    wins = sum(x["outcome"] == "WIN" for x in rows)
    losses = sum(x["outcome"] == "LOSS" for x in rows)
    draws = sum(x["outcome"] == "DRAW" for x in rows)
    decided = wins + losses
    accuracy = wins / decided * 100 if decided else None

    if len(rows) < 20:
        status = "INSUFFICIENT_SAMPLE"
    elif accuracy is not None and accuracy >= 55:
        status = "HISTORICALLY_STRONG"
    elif accuracy is not None and accuracy < 45:
        status = "WEAK_HISTORICAL_RESULT"
    else:
        status = "NEUTRAL"

    profiles["|".join(key)] = {
        "timeframe": key[0],
        "grade": key[1],
        "direction": key[2],
        "sample_size": len(rows),
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "accuracy_percent": round(accuracy, 2) if accuracy is not None else None,
        "status": status
    }

quality = market.get("signal_quality", {}).get("results", {})
confluence = market.get("ai_confluence", {}).get("results", {})
adaptive = {}

for symbol, q in quality.items():
    mtf = confluence.get(symbol, {})
    direction = mtf.get("direction", "WAIT")
    timeframe = "15m"
    key = f"{timeframe}|{q.get('grade', 'UNKNOWN')}|{direction}"
    profile = profiles.get(key)

    if not profile:
        decision = "WAIT_FOR_MORE_EVIDENCE"
    elif profile["sample_size"] < 20:
        decision = "WAIT_FOR_MORE_EVIDENCE"
    elif profile["status"] == "WEAK_HISTORICAL_RESULT":
        decision = "CAUTION"
    elif profile["status"] == "HISTORICALLY_STRONG":
        decision = "HISTORICAL_SUPPORT"
    else:
        decision = "NEUTRAL"

    adaptive[symbol] = {
        "grade": q.get("grade"),
        "direction": direction,
        "profile_key": key,
        "historical_profile": profile,
        "decision": decision
    }

market["adaptive_intelligence"] = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "method": "historical_grouped_outcome_filter",
    "minimum_sample": 20,
    "profiles": profiles,
    "results": adaptive
}

MARKET.write_text(json.dumps(market, indent=2))
print(f"Adaptive profiles: {len(profiles)} | Assets assessed: {len(adaptive)}")
