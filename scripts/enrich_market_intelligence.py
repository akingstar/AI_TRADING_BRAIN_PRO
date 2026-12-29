import json
import math
import time
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "data" / "market.json"
TIMEFRAMES = ("5m", "15m", "1h", "4h")
LIMIT = 100

def request_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.loads(response.read().decode())

def symbols_in(obj, found):
    if isinstance(obj, dict):
        value = obj.get("symbol") or obj.get("ticker") or obj.get("pair")
        if isinstance(value, str):
            value = value.upper()
            if value.endswith("USDT") and value.isalnum():
                found.add(value)
        for v in obj.values():
            if isinstance(v, (dict, list)):
                symbols_in(v, found)
    elif isinstance(obj, list):
        for v in obj:
            symbols_in(v, found)

def ema(values, period):
    if len(values) < period:
        return None
    alpha = 2 / (period + 1)
    result = sum(values[:period]) / period
    for value in values[period:]:
        result = value * alpha + result * (1 - alpha)
    return result

def rsi(values, period=14):
    if len(values) <= period:
        return None
    changes = [values[i] - values[i-1] for i in range(1, len(values))]
    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period-1) + gains[i]) / period
        avg_loss = (avg_loss * (period-1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    return 100 - 100 / (1 + avg_gain / avg_loss)

def analyze(candles):
    highs = [float(x[2]) for x in candles]
    lows = [float(x[3]) for x in candles]
    closes = [float(x[4]) for x in candles]
    volumes = [float(x[5]) for x in candles]
    if len(closes) < 55:
        return None

    e20 = ema(closes, 20)
    e50 = ema(closes, 50)
    current = closes[-1]
    previous = closes[-2]
    changes = []
    for i in range(1, len(closes)):
        if closes[i-1] > 0:
            changes.append(closes[i] / closes[i-1] - 1)

    tr = []
    for i in range(1, len(candles)):
        tr.append(max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i-1]),
            abs(lows[i] - closes[i-1])
        ))
    atr = sum(tr[-14:]) / 14 if len(tr) >= 14 else None
    avg_volume = sum(volumes[-21:-1]) / 20
    volume_ratio = volumes[-1] / avg_volume if avg_volume > 0 else None
    volatility = math.sqrt(sum(x*x for x in changes[-20:]) / min(20, len(changes))) * 100
    trend_strength = abs(e20 - e50) / current * 100 if current else 0

    if e20 > e50 and current > e20:
        trend = "BULLISH"
    elif e20 < e50 and current < e20:
        trend = "BEARISH"
    else:
        trend = "SIDEWAYS"

    if volatility >= 2.5:
        regime = "HIGH_VOLATILITY"
    elif trend_strength >= 1.0:
        regime = "TRENDING"
    else:
        regime = "RANGING"

    return {
        "price": current,
        "ema20": round(e20, 8),
        "ema50": round(e50, 8),
        "rsi14": round(rsi(closes), 2),
        "atr14": round(atr, 8) if atr is not None else None,
        "atr_percent": round(atr / current * 100, 4) if atr and current else None,
        "realized_volatility_percent": round(volatility, 4),
        "volume_ratio": round(volume_ratio, 3) if volume_ratio is not None else None,
        "trend_strength_percent": round(trend_strength, 4),
        "trend": trend,
        "regime": regime,
        "candle_time": int(candles[-1][0])
    }

market = json.loads(FILE.read_text())
found = set()
symbols_in(market, found)
symbols = sorted(found)[:15]

results = {}
errors = []
for symbol in symbols:
    results[symbol] = {}
    for timeframe in TIMEFRAMES:
        try:
            url = (
                "https://api.binance.com/api/v3/klines"
                f"?symbol={symbol}&interval={timeframe}&limit={LIMIT}"
            )
            candles = request_json(url)
            result = analyze(candles)
            if result:
                results[symbol][timeframe] = result
            time.sleep(0.12)
        except Exception as exc:
            errors.append({"symbol": symbol, "timeframe": timeframe, "error": str(exc)[:180]})

market["market_intelligence"] = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "source": "Binance public klines",
    "symbols_processed": len(symbols),
    "timeframes": list(TIMEFRAMES),
    "results": results,
    "errors": errors[:30]
}
FILE.write_text(json.dumps(market, indent=2))
print(f"Market intelligence updated: {len(results)} symbols; {sum(map(len, results.values()))} timeframe records; {len(errors)} errors.")
