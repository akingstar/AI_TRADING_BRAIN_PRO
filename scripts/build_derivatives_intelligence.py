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

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"})
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=12) as r:
        result = json.loads(r.read().decode())
    return result, round((time.monotonic() - start) * 1000, 2)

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

try:
    premium, premium_latency = fetch("https://fapi.binance.com/fapi/v1/premiumIndex")
    premium_map = {
        x["symbol"]: x for x in premium
        if isinstance(x, dict) and x.get("symbol") in symbols
    }
except Exception as e:
    premium_map = {}
    premium_latency = None
    errors.append({"source": "premium_index", "error": str(e)[:160]})

def analyze(symbol):
    item = premium_map.get(symbol)
    if not item:
        raise ValueError("Premium index unavailable")
    oi, latency = fetch(
        "https://fapi.binance.com/fapi/v1/openInterest?symbol=" + symbol
    )
    mark = float(item.get("markPrice") or 0)
    index = float(item.get("indexPrice") or 0)
    funding = float(item.get("lastFundingRate") or 0)
    interest = float(oi.get("openInterest") or 0)
    basis = ((mark-index)/index*10000) if index else None

    if funding >= 0.001:
        funding_state = "EXTREME_POSITIVE"
    elif funding >= 0.0003:
        funding_state = "POSITIVE"
    elif funding <= -0.001:
        funding_state = "EXTREME_NEGATIVE"
    elif funding <= -0.0003:
        funding_state = "NEGATIVE"
    else:
        funding_state = "NEUTRAL"

    return {
        "symbol": symbol,
        "mark_price": mark,
        "index_price": index,
        "basis_bps": round(basis, 3) if basis is not None else None,
        "funding_rate": funding,
        "funding_pct": round(funding*100, 5),
        "funding_state": funding_state,
        "open_interest_contracts": interest,
        "next_funding_time": item.get("nextFundingTime"),
        "latency_ms": latency
    }

with ThreadPoolExecutor(max_workers=5) as pool:
    futures = {pool.submit(analyze, s): s for s in symbols}
    for future in as_completed(futures):
        try:
            results.append(future.result())
        except Exception as e:
            errors.append({"symbol": futures[future], "error": str(e)[:140]})

results.sort(key=lambda x: abs(x["funding_rate"]), reverse=True)
now = datetime.now(timezone.utc).isoformat()

summary = {
    "requested": len(symbols),
    "analyzed": len(results),
    "extreme_positive": sum(x["funding_state"] == "EXTREME_POSITIVE" for x in results),
    "positive": sum(x["funding_state"] == "POSITIVE" for x in results),
    "neutral": sum(x["funding_state"] == "NEUTRAL" for x in results),
    "negative": sum(x["funding_state"] == "NEGATIVE" for x in results),
    "extreme_negative": sum(x["funding_state"] == "EXTREME_NEGATIVE" for x in results),
    "errors": len(errors)
}

report = {
    "generated_at": now,
    "source": "binance_usdm_public_api",
    "funding_interval_note": "Funding rate is the latest published rate, not a guaranteed future rate.",
    "summary": summary,
    "premium_index_latency_ms": premium_latency,
    "markets": results,
    "errors": errors
}

(DATA / "derivatives_intelligence.json").write_text(json.dumps(report, indent=2))

history = load(DATA / "derivatives_history.json", [])
if not isinstance(history, list):
    history = []
history.insert(0, {
    "generated_at": now,
    **summary
})
(DATA / "derivatives_history.json").write_text(json.dumps(history[:200], indent=2))

print("Derivatives intelligence:", json.dumps(summary))
