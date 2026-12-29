import json, time, urllib.request
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

def load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default

def fetch(symbol):
    url = f"https://api.binance.com/api/v3/aggTrades?symbol={symbol}&limit=1000"
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"})
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=12) as r:
        trades = json.loads(r.read().decode())
    latency = round((time.monotonic() - start) * 1000, 2)
    values = []
    for t in trades:
        price, qty = float(t["p"]), float(t["q"])
        values.append({
            "price": price,
            "quote": price * qty,
            "buyer_is_maker": bool(t["m"]),
            "time": int(t["T"])
        })
    if not values:
        raise ValueError("No aggregate trades returned")
    total = sum(x["quote"] for x in values)
    avg = total / len(values)
    threshold = max(avg * 5, 10000)
    large = [x for x in values if x["quote"] >= threshold]
    buy = sum(x["quote"] for x in large if not x["buyer_is_maker"])
    sell = sum(x["quote"] for x in large if x["buyer_is_maker"])
    large_total = buy + sell
    return {
        "symbol": symbol,
        "trades_sampled": len(values),
        "sample_quote_volume": round(total, 2),
        "large_trade_threshold_quote": round(threshold, 2),
        "large_trade_count": len(large),
        "large_buy_quote": round(buy, 2),
        "large_sell_quote": round(sell, 2),
        "large_trade_imbalance_pct": round((buy-sell)/large_total*100, 2) if large_total else 0,
        "largest_trade_quote": round(max(x["quote"] for x in values), 2),
        "latest_trade_ms": max(x["time"] for x in values),
        "latency_ms": latency,
        "status": "LARGE_BUY_DOMINANT" if large_total and buy/large_total >= .65 else
                  "LARGE_SELL_DOMINANT" if large_total and sell/large_total >= .65 else
                  "MIXED_OR_NO_LARGE_TRADES"
    }

market = load(DATA / "market.json", {})
symbols = set()
for rows in (market.get("timeframes") or {}).values():
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                symbol = row.get("symbol")
                if isinstance(symbol, str) and symbol.endswith("USDT"):
                    symbols.add(symbol)

symbols = sorted(symbols)[:40]
results, errors = [], []
with ThreadPoolExecutor(max_workers=5) as pool:
    futures = {pool.submit(fetch, s): s for s in symbols}
    for future in as_completed(futures):
        try:
            results.append(future.result())
        except Exception as e:
            errors.append({"symbol": futures[future], "error": str(e)[:140]})

results.sort(key=lambda x: abs(x["large_trade_imbalance_pct"]), reverse=True)
now = datetime.now(timezone.utc).isoformat()
summary = {
    "symbols_requested": len(symbols),
    "symbols_analyzed": len(results),
    "large_buy_dominant": sum(x["status"] == "LARGE_BUY_DOMINANT" for x in results),
    "large_sell_dominant": sum(x["status"] == "LARGE_SELL_DOMINANT" for x in results),
    "mixed": sum(x["status"] == "MIXED_OR_NO_LARGE_TRADES" for x in results),
    "errors": len(errors)
}
report = {
    "generated_at": now,
    "source": "binance_public_aggregate_trades",
    "method": "sample_relative_large_trade_threshold",
    "summary": summary,
    "markets": results,
    "errors": errors
}
(DATA / "whale_intelligence.json").write_text(json.dumps(report, indent=2))
history = load(DATA / "whale_history.json", [])
if not isinstance(history, list):
    history = []
history.insert(0, {"generated_at": now, **summary})
(DATA / "whale_history.json").write_text(json.dumps(history[:200], indent=2))
print("Whale intelligence:", json.dumps(summary))
