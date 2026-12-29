import json, math
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

def load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default

market = load(DATA / "market.json", {})
liquidity = load(DATA / "liquidity_intelligence.json", {})
whales = load(DATA / "whale_intelligence.json", {})
exchange = load(DATA / "exchange_consensus.json", {})

def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None

def normalize_rows():
    output = {}
    for timeframe, rows in (market.get("timeframes") or {}).items():
        if not isinstance(rows, list):
            continue
        for row in rows:
            if isinstance(row, dict) and isinstance(row.get("symbol"), str):
                output.setdefault(row["symbol"], {})[timeframe] = row
    return output

liq = {x.get("symbol"): x for x in liquidity.get("markets", []) if isinstance(x, dict)}
whale = {x.get("symbol"): x for x in whales.get("markets", []) if isinstance(x, dict)}
exch = {x.get("symbol"): x for x in exchange.get("comparisons", []) if isinstance(x, dict)}

anomalies = []
for symbol, frames in normalize_rows().items():
    flags = []
    metrics = {}
    for tf, row in frames.items():
        change = number(row.get("change_pct", row.get("price_change_pct")))
        volume_ratio = number(row.get("volume_ratio"))
        atr = number(row.get("atr"))
        high = number(row.get("high"))
        low = number(row.get("low"))
        open_price = number(row.get("open"))
        close = number(row.get("price", row.get("close")))
        if change is not None and abs(change) >= 5:
            flags.append({"type": "EXTREME_PRICE_MOVE", "timeframe": tf, "value": round(change, 3)})
        if volume_ratio is not None and volume_ratio >= 4:
            flags.append({"type": "ABNORMAL_VOLUME", "timeframe": tf, "value": round(volume_ratio, 2)})
        if all(x is not None for x in (high, low, open_price, close)) and high > low:
            candle_range = high - low
            upper_wick = high - max(open_price, close)
            lower_wick = min(open_price, close) - low
            wick_ratio = max(upper_wick, lower_wick) / candle_range
            if wick_ratio >= .75:
                flags.append({"type": "EXTREME_WICK", "timeframe": tf, "value": round(wick_ratio, 3)})
        if atr is not None and close and atr / close >= .05:
            flags.append({"type": "EXTREME_ATR", "timeframe": tf, "value": round(atr / close * 100, 2)})
        metrics[tf] = {"change_pct": change, "volume_ratio": volume_ratio}

    l = liq.get(symbol)
    if l:
        spread = number(l.get("spread_bps"))
        imbalance = number(l.get("imbalance"))
        if spread is not None and spread >= 30:
            flags.append({"type": "WIDE_ORDERBOOK_SPREAD", "value": spread})
        if imbalance is not None and abs(imbalance) >= .75:
            flags.append({"type": "EXTREME_BOOK_IMBALANCE", "value": round(imbalance, 3)})

    w = whale.get(symbol)
    if w:
        imbalance = number(w.get("large_trade_imbalance_pct"))
        if imbalance is not None and abs(imbalance) >= 80:
            flags.append({"type": "LARGE_TRADE_IMBALANCE", "value": imbalance})

    e = exch.get(symbol)
    if e:
        divergence = number(e.get("divergence_bps"))
        if divergence is not None and divergence >= 30:
            flags.append({"type": "CROSS_EXCHANGE_DIVERGENCE", "value": divergence})

    if flags:
        unique = {(f["type"], f.get("timeframe", "")): f for f in flags}
        flags = list(unique.values())
        anomalies.append({
            "symbol": symbol,
            "risk_level": "HIGH" if len(flags) >= 3 else "MODERATE" if len(flags) >= 2 else "WATCH",
            "anomaly_count": len(flags),
            "flags": flags,
            "timeframe_metrics": metrics
        })

anomalies.sort(key=lambda x: ({"HIGH": 3, "MODERATE": 2, "WATCH": 1}[x["risk_level"]], x["anomaly_count"]), reverse=True)
now = datetime.now(timezone.utc).isoformat()
summary = {
    "markets_scanned": len(normalize_rows()),
    "markets_flagged": len(anomalies),
    "high_risk": sum(x["risk_level"] == "HIGH" for x in anomalies),
    "moderate": sum(x["risk_level"] == "MODERATE" for x in anomalies),
    "watch": sum(x["risk_level"] == "WATCH" for x in anomalies)
}
report = {
    "generated_at": now,
    "method": "rule_based_anomaly_detection",
    "warning": "Anomaly flags are not proof of manipulation.",
    "summary": summary,
    "anomalies": anomalies[:200],
    "data_sources": {
        "market": bool(market),
        "liquidity": bool(liquidity),
        "whale": bool(whales),
        "exchange": bool(exchange)
    }
}
(DATA / "market_anomalies.json").write_text(json.dumps(report, indent=2))
history = load(DATA / "market_anomaly_history.json", [])
if not isinstance(history, list):
    history = []
history.insert(0, {"generated_at": now, **summary})
(DATA / "market_anomaly_history.json").write_text(json.dumps(history[:200], indent=2))
print("Market anomaly engine:", json.dumps(summary))
