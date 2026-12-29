import json, math, urllib.request, time
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

def load(name, default):
    try:
        return json.loads((DATA / name).read_text())
    except Exception:
        return default

def fetch(symbol):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=15m&limit=100"
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"})
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=12) as r:
        rows = json.loads(r.read().decode())
    return rows, round((time.monotonic()-start)*1000, 2)

def analyze(symbol):
    rows, latency = fetch(symbol)
    candles = []
    for r in rows[:-1]:
        candles.append({
            "time": int(r[0]),
            "open": float(r[1]),
            "high": float(r[2]),
            "low": float(r[3]),
            "close": float(r[4]),
            "volume": float(r[5])
        })
    if len(candles) < 30:
        raise ValueError("Insufficient candle history")

    highs = [(i, c["high"]) for i, c in enumerate(candles)
             if i >= 2 and i < len(candles)-2
             and c["high"] > max(x["high"] for x in candles[i-2:i])
             and c["high"] >= max(x["high"] for x in candles[i+1:i+3])]
    lows = [(i, c["low"]) for i, c in enumerate(candles)
            if i >= 2 and i < len(candles)-2
            and c["low"] < min(x["low"] for x in candles[i-2:i])
            and c["low"] <= min(x["low"] for x in candles[i+1:i+3])]

    if not highs or not lows:
        raise ValueError("No confirmed swing structure")

    last = candles[-1]
    previous_high = next((v for i, v in reversed(highs) if i < len(candles)-1), None)
    previous_low = next((v for i, v in reversed(lows) if i < len(candles)-1), None)

    if previous_high is None or previous_low is None:
        raise ValueError("Swing levels unavailable")

    recent = candles[-20:]
    avg_volume = sum(c["volume"] for c in recent[:-1]) / max(len(recent)-1, 1)
    volume_ratio = last["volume"] / avg_volume if avg_volume else 0

    bullish_bos = last["close"] > previous_high
    bearish_bos = last["close"] < previous_low
    bullish_sweep = last["low"] < previous_low and last["close"] > previous_low
    bearish_sweep = last["high"] > previous_high and last["close"] < previous_high

    older_high = next((v for i, v in reversed(highs) if i < len(candles)-15), None)
    older_low = next((v for i, v in reversed(lows) if i < len(candles)-15), None)
    prior_bias = "BULLISH" if older_high and last["close"] > older_high else \
                 "BEARISH" if older_low and last["close"] < older_low else "NEUTRAL"

    if bullish_bos:
        structure = "BULLISH_BOS"
    elif bearish_bos:
        structure = "BEARISH_BOS"
    elif bullish_sweep:
        structure = "BULLISH_LIQUIDITY_SWEEP"
    elif bearish_sweep:
        structure = "BEARISH_LIQUIDITY_SWEEP"
    else:
        structure = "RANGE_OR_UNCONFIRMED"

    if prior_bias == "BEARISH" and bullish_bos:
        character = "BULLISH_CHOCH"
    elif prior_bias == "BULLISH" and bearish_bos:
        character = "BEARISH_CHOCH"
    else:
        character = "NO_CONFIRMED_CHOCH"

    direction = "BULLISH" if bullish_bos or bullish_sweep else \
                "BEARISH" if bearish_bos or bearish_sweep else "NEUTRAL"

    return {
        "symbol": symbol,
        "timeframe": "15m",
        "close": last["close"],
        "swing_high": previous_high,
        "swing_low": previous_low,
        "structure": structure,
        "character_change": character,
        "direction": direction,
        "volume_ratio": round(volume_ratio, 3),
        "volume_confirmed": volume_ratio >= 1.5,
        "bullish_sweep": bullish_sweep,
        "bearish_sweep": bearish_sweep,
        "latency_ms": latency
    }

market = load("market.json", {})
symbols = set()
for rows in (market.get("timeframes") or {}).values():
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                s = row.get("symbol")
                if isinstance(s, str) and s.endswith("USDT"):
                    symbols.add(s)

symbols = sorted(symbols)[:40]
results, errors = [], []

with ThreadPoolExecutor(max_workers=5) as pool:
    futures = {pool.submit(analyze, s): s for s in symbols}
    for future in as_completed(futures):
        try:
            results.append(future.result())
        except Exception as e:
            errors.append({"symbol": futures[future], "error": str(e)[:140]})

results.sort(key=lambda x: (x["character_change"] != "NO_CONFIRMED_CHOCH",
                            x["volume_confirmed"]), reverse=True)

now = datetime.now(timezone.utc).isoformat()
summary = {
    "markets_requested": len(symbols),
    "markets_analyzed": len(results),
    "bullish": sum(x["direction"] == "BULLISH" for x in results),
    "bearish": sum(x["direction"] == "BEARISH" for x in results),
    "neutral": sum(x["direction"] == "NEUTRAL" for x in results),
    "bullish_sweeps": sum(x["bullish_sweep"] for x in results),
    "bearish_sweeps": sum(x["bearish_sweep"] for x in results),
    "choch": sum(x["character_change"] != "NO_CONFIRMED_CHOCH" for x in results),
    "errors": len(errors)
}

report = {
    "generated_at": now,
    "source": "binance_public_15m_klines",
    "method": "confirmed_fractal_swings_and_close_based_structure",
    "warning": "Structure and liquidity-sweep labels are heuristic, not verified institutional order flow.",
    "summary": summary,
    "markets": results,
    "errors": errors
}
(DATA / "smart_money_intelligence.json").write_text(json.dumps(report, indent=2))

history = load("smart_money_history.json", [])
if not isinstance(history, list):
    history = []
history.insert(0, {"generated_at": now, **summary})
(DATA / "smart_money_history.json").write_text(json.dumps(history[:200], indent=2))
print("Smart money intelligence:", json.dumps(summary))
