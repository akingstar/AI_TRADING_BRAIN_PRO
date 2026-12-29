import json
from pathlib import Path
from datetime import datetime, timezone

root = Path(__file__).resolve().parents[1]
market_file = root / "data" / "market.json"

if not market_file.exists():
    raise SystemExit("Market data missing; reliability report not generated")

data = json.loads(market_file.read_text())
timeframes = data.get("timeframes", {})
symbols = set()

for tf, rows in timeframes.items():
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict) and row.get("symbol"):
                symbols.add(row["symbol"])

report = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "market_json_valid": isinstance(data, dict),
    "timeframes_available": len(timeframes),
    "symbols_available": len(symbols),
    "retry_policy": {
        "attempts": 4,
        "base_backoff_seconds": 1,
        "max_backoff_seconds": 20,
        "timeout_seconds": 20,
        "http_retry_codes": [418, 429, 500, 502, 503, 504]
    },
    "status": "HEALTHY" if symbols and timeframes else "DEGRADED"
}

out = root / "data" / "reliability.json"
out.write_text(json.dumps(report, indent=2))
print("Cloud reliability:", report["status"])
