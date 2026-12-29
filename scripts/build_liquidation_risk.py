import json, math
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

def load(name, default):
    try:
        return json.loads((DATA / name).read_text())
    except Exception:
        return default

def num(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None

derivatives = load("derivatives_intelligence.json", {})
liquidity = load("liquidity_intelligence.json", {})
anomalies = load("market_anomalies.json", {})
market = load("market.json", {})

deriv = {x.get("symbol"): x for x in derivatives.get("markets", []) if isinstance(x, dict)}
liq = {x.get("symbol"): x for x in liquidity.get("markets", []) if isinstance(x, dict)}
anom = {x.get("symbol"): x for x in anomalies.get("anomalies", []) if isinstance(x, dict)}

volatility = {}
for timeframe, rows in (market.get("timeframes") or {}).items():
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict) and row.get("symbol"):
                atr, price = num(row.get("atr")), num(row.get("price", row.get("close")))
                if atr and price and price > 0:
                    volatility.setdefault(row["symbol"], []).append(atr / price * 100)

reports = []
for symbol, d in deriv.items():
    funding = num(d.get("funding_rate")) or 0
    basis = abs(num(d.get("basis_bps")) or 0)
    l = liq.get(symbol, {})
    imbalance = num(l.get("imbalance")) or 0
    spread = num(l.get("spread_bps")) or 0
    atr_values = volatility.get(symbol, [])
    atr_pct = max(atr_values) if atr_values else 0
    anomaly_count = int(anom.get(symbol, {}).get("anomaly_count", 0))

    funding_score = min(abs(funding) / 0.001 * 25, 25)
    basis_score = min(basis / 30 * 15, 15)
    liquidity_score = min(spread / 30 * 15, 15)
    volatility_score = min(atr_pct / 5 * 20, 20)
    imbalance_score = min(abs(imbalance) * 15, 15)
    anomaly_score = min(anomaly_count * 2, 10)

    score = round(min(
        funding_score + basis_score + liquidity_score +
        volatility_score + imbalance_score + anomaly_score, 100
    ), 1)

    if funding > 0.0003:
        vulnerable = "LONG_CROWDING"
    elif funding < -0.0003:
        vulnerable = "SHORT_CROWDING"
    else:
        vulnerable = "NO_CLEAR_FUNDING_BIAS"

    level = "HIGH" if score >= 65 else "ELEVATED" if score >= 40 else "MODERATE" if score >= 20 else "LOW"

    reports.append({
        "symbol": symbol,
        "risk_score": score,
        "risk_level": level,
        "crowding_bias": vulnerable,
        "funding_rate": funding,
        "basis_bps": round(basis, 3),
        "spread_bps": round(spread, 3),
        "orderbook_imbalance": imbalance,
        "atr_pct": round(atr_pct, 3),
        "anomaly_count": anomaly_count,
        "components": {
            "funding": round(funding_score, 1),
            "basis": round(basis_score, 1),
            "liquidity": round(liquidity_score, 1),
            "volatility": round(volatility_score, 1),
            "imbalance": round(imbalance_score, 1),
            "anomalies": round(anomaly_score, 1)
        }
    })

reports.sort(key=lambda x: x["risk_score"], reverse=True)
now = datetime.now(timezone.utc).isoformat()

summary = {
    "markets_analyzed": len(reports),
    "high_risk": sum(x["risk_level"] == "HIGH" for x in reports),
    "elevated": sum(x["risk_level"] == "ELEVATED" for x in reports),
    "moderate": sum(x["risk_level"] == "MODERATE" for x in reports),
    "low": sum(x["risk_level"] == "LOW" for x in reports),
    "long_crowding": sum(x["crowding_bias"] == "LONG_CROWDING" for x in reports),
    "short_crowding": sum(x["crowding_bias"] == "SHORT_CROWDING" for x in reports)
}

report = {
    "generated_at": now,
    "method": "heuristic_composite_risk_score",
    "warning": "Estimated vulnerability only; not actual liquidation prices or verified liquidation events.",
    "summary": summary,
    "markets": reports[:200]
}

(DATA / "liquidation_risk.json").write_text(json.dumps(report, indent=2))
history = load("liquidation_risk_history.json", [])
if not isinstance(history, list):
    history = []
history.insert(0, {"generated_at": now, **summary})
(DATA / "liquidation_risk_history.json").write_text(json.dumps(history[:200], indent=2))
print("Liquidation risk:", json.dumps(summary))
