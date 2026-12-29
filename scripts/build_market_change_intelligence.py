import json, hashlib
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
VAULT = DATA / "vault"
MARKET = DATA / "market.json"
HISTORY = DATA / "market_change_history.json"

if not MARKET.exists():
    raise SystemExit("Market data unavailable")

market = json.loads(MARKET.read_text())
if not isinstance(market, dict):
    raise SystemExit("Invalid market structure")

def normalize(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def signature(obj):
    return hashlib.sha256(normalize(obj).encode()).hexdigest()

def extract_signals(obj):
    result = {}
    timeframes = obj.get("timeframes", {})
    if not isinstance(timeframes, dict):
        return result

    for tf, rows in timeframes.items():
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            symbol = row.get("symbol")
            if not symbol:
                continue
            side = str(
                row.get("signal") or row.get("direction") or
                row.get("action") or row.get("side") or "UNKNOWN"
            ).upper()
            score = row.get("score", row.get("confidence"))
            result[f"{tf}|{symbol}"] = {
                "timeframe": tf,
                "symbol": symbol,
                "side": side,
                "score": score,
                "hash": signature(row)
            }
    return result

current = extract_signals(market)
previous = {}

index_file = VAULT / "index.json"
if index_file.exists():
    index = json.loads(index_file.read_text())
    if isinstance(index, list) and len(index) >= 2:
        previous_file = VAULT / (index[1].get("version", "") + ".json")
        if previous_file.exists():
            snap = json.loads(previous_file.read_text())
            previous = extract_signals(snap.get("market", {}))

added = []
removed = []
reversed_signals = []
changed_scores = []
modified = []

for key, item in current.items():
    old = previous.get(key)
    if old is None:
        added.append(item)
        continue
    if old["side"] != item["side"]:
        reversed_signals.append({
            "timeframe": item["timeframe"],
            "symbol": item["symbol"],
            "previous": old["side"],
            "current": item["side"]
        })
    if old.get("score") != item.get("score"):
        changed_scores.append({
            "timeframe": item["timeframe"],
            "symbol": item["symbol"],
            "previous": old.get("score"),
            "current": item.get("score")
        })
    if old["hash"] != item["hash"]:
        modified.append(item)

for key, item in previous.items():
    if key not in current:
        removed.append(item)

try:
    history = json.loads(HISTORY.read_text())
    if not isinstance(history, list):
        history = []
except Exception:
    history = []

now = datetime.now(timezone.utc).isoformat()
event = {
    "generated_at": now,
    "current_signals": len(current),
    "previous_signals": len(previous),
    "new_signals": len(added),
    "removed_signals": len(removed),
    "reversals": len(reversed_signals),
    "score_changes": len(changed_scores),
    "modified_signals": len(modified),
    "changes": {
        "added": added[:100],
        "removed": removed[:100],
        "reversals": reversed_signals[:100],
        "score_changes": changed_scores[:100],
        "modified": modified[:100]
    }
}

history.insert(0, event)
history = history[:200]

HISTORY.write_text(json.dumps(history, indent=2))
report = {
    "generated_at": now,
    "baseline_available": bool(previous),
    "summary": {k: event[k] for k in (
        "current_signals", "previous_signals", "new_signals",
        "removed_signals", "reversals", "score_changes", "modified_signals"
    )},
    "latest_changes": event["changes"],
    "history_count": len(history)
}

(DATA / "market_changes.json").write_text(json.dumps(report, indent=2))
print("Market changes:", json.dumps(report["summary"]))
