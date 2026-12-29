import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
OUTPUT = DATA / "alerts.json"

def read(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default

def walk(obj, inherited_tf=None):
    if isinstance(obj, dict):
        tf = obj.get("timeframe") or obj.get("interval") or inherited_tf
        symbol = obj.get("symbol") or obj.get("ticker") or obj.get("pair")
        side = None
        for key in ("signal", "action", "direction", "recommendation", "side"):
            value = obj.get(key)
            if isinstance(value, str) and value.upper() in ("CALL", "PUT", "BUY", "SELL"):
                side = "CALL" if value.upper() in ("CALL", "BUY") else "PUT"
                break
        if symbol and side:
            score = obj.get("score", obj.get("confidence"))
            yield {
                "symbol": str(symbol).upper(),
                "timeframe": str(tf or "UNKNOWN"),
                "side": side,
                "score": score,
                "price": obj.get("price", obj.get("entry")),
                "source": "cloud_scanner"
            }
        for key, value in obj.items():
            if isinstance(value, (dict, list)):
                child_tf = key if key.lower() in ("1m","5m","15m","30m","1h","4h","1d") else tf
                yield from walk(value, child_tf)
    elif isinstance(obj, list):
        for item in obj:
            yield from walk(item, inherited_tf)

market = read(MARKET, {})
old = read(OUTPUT, {"alerts": []})
previous = old.get("alerts", []) if isinstance(old, dict) else []
seen = {
    (a.get("symbol"), a.get("timeframe"), a.get("side"))
    for a in previous if isinstance(a, dict)
}
found = {}
for item in walk(market):
    key = (item["symbol"], item["timeframe"], item["side"])
    found[key] = item

now = datetime.now(timezone.utc).isoformat()
new_alerts = []
for key, item in found.items():
    if key not in seen:
        item["detected_at"] = now
        item["event"] = "NEW_SIGNAL"
        new_alerts.append(item)

combined = new_alerts + [a for a in previous if isinstance(a, dict)]
combined = combined[:500]

payload = {
    "schema_version": 1,
    "generated_at": now,
    "new_alert_count": len(new_alerts),
    "total_alerts": len(combined),
    "alerts": combined
}
DATA.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(payload, indent=2))
print(f"New signals: {len(new_alerts)} | Stored alerts: {len(combined)}")
