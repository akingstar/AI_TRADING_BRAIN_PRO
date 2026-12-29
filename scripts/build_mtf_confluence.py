import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "data" / "market.json"

data = json.loads(FILE.read_text())
intelligence = data.get("market_intelligence", {})
results = intelligence.get("results", {})

weights = {"5m": 1, "15m": 2, "1h": 3, "4h": 4}
output = {}

for symbol, frames in results.items():
    bullish = 0
    bearish = 0
    available = 0
    readings = {}

    for tf, weight in weights.items():
        item = frames.get(tf)
        if not isinstance(item, dict):
            continue

        trend = item.get("trend")
        if trend not in ("BULLISH", "BEARISH", "SIDEWAYS"):
            continue

        available += weight
        if trend == "BULLISH":
            bullish += weight
        elif trend == "BEARISH":
            bearish += weight

        readings[tf] = {
            "trend": trend,
            "rsi14": item.get("rsi14"),
            "regime": item.get("regime"),
            "volume_ratio": item.get("volume_ratio")
        }

    total = bullish + bearish
    if available == 0 or total == 0:
        direction = "WAIT"
        alignment = 0
    elif bullish > bearish:
        direction = "BULLISH"
        alignment = round(bullish / total * 100, 1)
    elif bearish > bullish:
        direction = "BEARISH"
        alignment = round(bearish / total * 100, 1)
    else:
        direction = "CONFLICT"
        alignment = 50

    active = sum(
        1 for v in readings.values()
        if v["trend"] in ("BULLISH", "BEARISH")
    )

    if active < 2 or alignment < 70 or direction == "CONFLICT":
        classification = "LOW_ALIGNMENT"
        action = "WAIT"
    elif direction == "BULLISH":
        classification = "BULLISH_CONFLUENCE"
        action = "CALL_BIAS"
    else:
        classification = "BEARISH_CONFLUENCE"
        action = "PUT_BIAS"

    output[symbol] = {
        "direction": direction,
        "alignment_score": alignment,
        "bullish_weight": bullish,
        "bearish_weight": bearish,
        "active_timeframes": active,
        "classification": classification,
        "bias": action,
        "timeframes": readings
    }

data["ai_confluence"] = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "method": "weighted_mtf_trend_alignment",
    "weights": weights,
    "symbols_processed": len(output),
    "results": output
}

FILE.write_text(json.dumps(data, indent=2))
print(f"Confluence generated for {len(output)} symbols.")
