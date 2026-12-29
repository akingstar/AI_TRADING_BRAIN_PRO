import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "data" / "market.json"
data = json.loads(FILE.read_text())

intel = data.get("market_intelligence", {}).get("results", {})
confluence = data.get("ai_confluence", {}).get("results", {})
output = {}

for symbol, frames in intel.items():
    mtf = confluence.get(symbol, {})
    direction = mtf.get("direction", "WAIT")
    alignment = float(mtf.get("alignment_score") or 0)
    active = int(mtf.get("active_timeframes") or 0)

    score = alignment * 0.45
    reasons = []

    if active < 2:
        reasons.append("Insufficient timeframe data")
    if alignment < 70:
        reasons.append("Weak timeframe alignment")

    selected = frames.get("15m") or frames.get("5m") or frames.get("1h") or {}
    rsi = selected.get("rsi14")
    atr = selected.get("atr14")
    price = selected.get("price")
    vol = selected.get("volume_ratio")
    regime = selected.get("regime", "UNKNOWN")

    if rsi is not None:
        rsi = float(rsi)
        if direction == "BULLISH" and 45 <= rsi <= 68:
            score += 20
        elif direction == "BEARISH" and 32 <= rsi <= 55:
            score += 20
        else:
            reasons.append("RSI not aligned with directional bias")

    if vol is not None:
        vol = float(vol)
        if vol >= 1.2:
            score += 15
        elif vol < 0.7:
            reasons.append("Low relative volume")
        else:
            score += 7

    if regime == "TRENDING":
        score += 15
    elif regime == "HIGH_VOLATILITY":
        reasons.append("High volatility risk")
    else:
        reasons.append("Non-trending market regime")

    score = round(min(100, max(0, score)), 1)

    if regime == "HIGH_VOLATILITY":
        risk = "HIGH"
    elif atr is None or not price:
        risk = "UNKNOWN"
    elif float(atr) / float(price) >= 0.025:
        risk = "HIGH"
    elif float(atr) / float(price) >= 0.012:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    if score >= 80 and active >= 3 and risk == "LOW":
        grade = "A"
    elif score >= 65 and active >= 2 and risk != "HIGH":
        grade = "B"
    elif score >= 50:
        grade = "C"
    else:
        grade = "D"

    stop = target = None
    if price and atr and direction in ("BULLISH", "BEARISH"):
        price, atr = float(price), float(atr)
        if direction == "BULLISH":
            stop, target = price - 1.5 * atr, price + 2 * atr
        else:
            stop, target = price + 1.5 * atr, price - 2 * atr

    output[symbol] = {
        "quality_score": score,
        "grade": grade,
        "direction": direction,
        "risk_level": risk,
        "regime": regime,
        "rsi": rsi,
        "volume_ratio": vol,
        "reference_price": price,
        "atr": atr,
        "stop_reference": round(stop, 8) if stop is not None else None,
        "target_reference": round(target, 8) if target is not None else None,
        "reasons": reasons
    }

data["signal_quality"] = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "method": "technical_quality_heuristic",
    "symbols_processed": len(output),
    "results": output
}

FILE.write_text(json.dumps(data, indent=2))
print(f"Signal quality generated for {len(output)} symbols.")
