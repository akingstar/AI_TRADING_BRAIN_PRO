import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "data" / "market.json"
data = json.loads(FILE.read_text())

quality = data.get("signal_quality", {}).get("results", {})
confluence = data.get("ai_confluence", {}).get("results", {})
adaptive = data.get("adaptive_intelligence", {}).get("results", {})
intel = data.get("market_intelligence", {}).get("results", {})

candidates = []
for symbol, q in quality.items():
    mtf = confluence.get(symbol, {})
    ai = adaptive.get(symbol, {})
    frames = intel.get(symbol, {})
    direction = mtf.get("direction", "WAIT")
    if direction not in ("BULLISH", "BEARISH"):
        continue

    score = float(q.get("quality_score") or 0)
    alignment = float(mtf.get("alignment_score") or 0)
    risk = q.get("risk_level", "UNKNOWN")
    regime = q.get("regime", "UNKNOWN")
    evidence = ai.get("decision", "WAIT_FOR_MORE_EVIDENCE")

    if risk == "HIGH" or score < 60 or alignment < 70:
        continue
    if evidence in ("CAUTION", "WAIT_FOR_MORE_EVIDENCE"):
        continue

    volatility = (frames.get("15m") or frames.get("5m") or {}).get("atr_percent")
    volatility = float(volatility) if volatility is not None else 0
    weight = max(0.1, score / 100) * max(0.1, alignment / 100)
    if evidence != "HISTORICAL_SUPPORT":
        weight *= 0.5
    if volatility > 0:
        weight /= max(1, volatility / 1.0)

    candidates.append({
        "symbol": symbol,
        "direction": direction,
        "quality_score": score,
        "alignment_score": alignment,
        "risk_level": risk,
        "regime": regime,
        "adaptive_decision": evidence,
        "atr_percent": round(volatility, 4),
        "raw_weight": weight
    })

candidates.sort(key=lambda x: x["raw_weight"], reverse=True)
selected = candidates[:5]
total = sum(x["raw_weight"] for x in selected)

for item in selected:
    item["allocation_percent"] = round(
        min(20, item["raw_weight"] / total * 100), 2
    ) if total else 0
    item.pop("raw_weight", None)

allocation_total = sum(x["allocation_percent"] for x in selected)
warnings = []
if len(selected) < 3:
    warnings.append("Fewer than three qualifying assets; diversification is limited.")
if allocation_total > 80:
    warnings.append("Allocation exceeds the configured 80% exposure ceiling.")
if any(x["regime"] == "HIGH_VOLATILITY" for x in selected):
    warnings.append("High-volatility exposure detected.")

data["capital_intelligence"] = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "mode": "DEMO_RESEARCH_ONLY",
    "maximum_assets": 5,
    "maximum_single_asset_percent": 20,
    "maximum_total_exposure_percent": 80,
    "allocated_percent": round(allocation_total, 2),
    "unallocated_percent": round(max(0, 100-allocation_total), 2),
    "candidate_count": len(candidates),
    "warnings": warnings,
    "allocations": selected
}

FILE.write_text(json.dumps(data, indent=2))
print(f"Capital intelligence generated: {len(selected)} allocations.")
