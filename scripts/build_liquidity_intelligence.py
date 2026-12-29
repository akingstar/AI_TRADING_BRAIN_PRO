import json, time, urllib.request
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
OUT = DATA / "liquidity_intelligence.json"
HISTORY = DATA / "liquidity_history.json"
DATA.mkdir(exist_ok=True)

def load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default

def fetch(symbol):
    url = "https://api.binance.com/api/v3/depth?symbol=" + symbol + "&limit=100"
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"})
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
    latency = round((time.monotonic() - start) * 1000, 2)
    bids = [(float(p), float(q)) for p, q in data.get("bids", [])]
    asks = [(float(p), float(q)) for p, q in data.get("asks", [])]
    if not bids or not asks:
        raise ValueError("Empty order book")
    bid, ask = bids[0][0], asks[0][0]
    mid = (bid + ask) / 2
    bid_depth = sum(p*q for p, q in bids)
    ask_depth = sum(p*q for p, q in asks)
    total = bid_depth + ask_depth
    imbalance = (bid_depth - ask_depth) / total if total else 0
    spread = ((ask - bid) / mid * 10000) if mid else 0
    bid_wall = max((p*q for p, q in bids), default=0)
    ask_wall = max((p*q for p, q in asks), default=0)
    return {
        "symbol": symbol,
        "bid": bid,
        "ask": ask,
        "mid": mid,
        "spread_bps": round(spread, 3),
        "bid_depth_quote": round(bid_depth, 2),
        "ask_depth_quote": round(ask_depth, 2),
        "imbalance": round(imbalance, 4),
        "imbalance_pct": round(imbalance*100, 2),
        "bid_wall_quote": round(bid_wall, 2),
        "ask_wall_quote": round(ask_wall, 2),
        "latency_ms": latency,
        "status": "BUY_PRESSURE" if imbalance >= 0.20 else
                  "SELL_PRESSURE" if imbalance <= -0.20 else "BALANCED"
    }

market = load(MARKET, {})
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
    futures = {pool.submit(fetch, symbol): symbol for symbol in symbols}
    for future in as_completed(futures):
        symbol = futures[future]
        try:
            results.append(future.result())
        except Exception as e:
            errors.append({"symbol": symbol, "error": str(e)[:140]})

results.sort(key=lambda x: abs(x["imbalance"]), reverse=True)
now = datetime.now(timezone.utc).isoformat()
summary = {
    "symbols_requested": len(symbols),
    "symbols_analyzed": len(results),
    "buy_pressure": sum(x["status"] == "BUY_PRESSURE" for x in results),
    "sell_pressure": sum(x["status"] == "SELL_PRESSURE" for x in results),
    "balanced": sum(x["status"] == "BALANCED" for x in results),
    "errors": len(errors)
}
report = {
    "generated_at": now,
    "source": "binance_public_order_book",
    "method": "top_100_levels_quote_notional",
    "summary": summary,
    "markets": results,
    "errors": errors
}
OUT.write_text(json.dumps(report, indent=2))
history = load(HISTORY, [])
if not isinstance(history, list):
    history = []
history.insert(0, {"generated_at": now, **summary})
HISTORY.write_text(json.dumps(history[:200], indent=2))
print("Liquidity intelligence:", json.dumps(summary))
