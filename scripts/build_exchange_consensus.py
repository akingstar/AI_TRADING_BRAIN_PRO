import json, time, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
OUTPUT = DATA / "exchange_consensus.json"
HISTORY = DATA / "exchange_consensus_history.json"
DATA.mkdir(exist_ok=True)

def fetch(url):
    started = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"})
    with urllib.request.urlopen(req, timeout=12) as response:
        payload = json.loads(response.read().decode())
    return payload, round((time.monotonic() - started) * 1000, 2)

def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default

market = load_json(MARKET, {})
symbols = set()

for timeframe, rows in (market.get("timeframes") or {}).items():
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                symbol = row.get("symbol")
                if isinstance(symbol, str) and symbol.endswith("USDT"):
                    symbols.add(symbol)

symbols = sorted(symbols)[:100]
results = {}
health = {}

try:
    data, latency = fetch("https://api.binance.com/api/v3/ticker/price")
    results["binance"] = {
        str(x["symbol"]): float(x["price"])
        for x in data if x.get("symbol") in symbols
    }
    health["binance"] = {"available": True, "latency_ms": latency}
except Exception as e:
    results["binance"] = {}
    health["binance"] = {"available": False, "error": str(e)[:180]}

try:
    data, latency = fetch("https://api.bybit.com/v5/market/tickers?category=linear")
    rows = data.get("result", {}).get("list", [])
    results["bybit"] = {
        str(x["symbol"]): float(x["lastPrice"])
        for x in rows
        if x.get("symbol") in symbols and float(x.get("lastPrice") or 0) > 0
    }
    health["bybit"] = {"available": True, "latency_ms": latency}
except Exception as e:
    results["bybit"] = {}
    health["bybit"] = {"available": False, "error": str(e)[:180]}

comparisons = []
for symbol in symbols:
    a = results["binance"].get(symbol)
    b = results["bybit"].get(symbol)
    if not a or not b or a <= 0 or b <= 0:
        comparisons.append({
            "symbol": symbol,
            "status": "INSUFFICIENT_DATA",
            "binance": a,
            "bybit": b
        })
        continue

    mid = (a + b) / 2
    divergence = abs(a - b) / mid * 10000
    comparisons.append({
        "symbol": symbol,
        "binance": a,
        "bybit": b,
        "divergence_bps": round(divergence, 2),
        "status": "HIGH_DIVERGENCE" if divergence >= 30 else
                  "MODERATE_DIVERGENCE" if divergence >= 10 else "ALIGNED"
    })

valid = [x for x in comparisons if "divergence_bps" in x]
now = datetime.now(timezone.utc).isoformat()

report = {
    "generated_at": now,
    "source": "public_exchange_tickers",
    "symbols_checked": len(symbols),
    "symbols_compared": len(valid),
    "health": health,
    "summary": {
        "aligned": sum(x["status"] == "ALIGNED" for x in comparisons),
        "moderate_divergence": sum(x["status"] == "MODERATE_DIVERGENCE" for x in comparisons),
        "high_divergence": sum(x["status"] == "HIGH_DIVERGENCE" for x in comparisons),
        "insufficient_data": sum(x["status"] == "INSUFFICIENT_DATA" for x in comparisons)
    },
    "comparisons": comparisons
}

OUTPUT.write_text(json.dumps(report, indent=2))
history = load_json(HISTORY, [])
if not isinstance(history, list):
    history = []
history.insert(0, {
    "generated_at": now,
    "symbols_compared": len(valid),
    **report["summary"]
})
HISTORY.write_text(json.dumps(history[:200], indent=2))
print("Exchange consensus:", json.dumps(report["summary"]))
