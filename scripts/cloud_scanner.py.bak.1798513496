import json
import os
import time
import urllib.request
from datetime import datetime, timezone

BASE = "https://api.binance.com/api/v3"
TIMEFRAMES = ["5m", "15m", "1h", "4h"]
LIMIT = 20

def api(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"}
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read())

def ema(values, period):
    if len(values) < period:
        return []
    alpha = 2 / (period + 1)
    value = sum(values[:period]) / period
    result = [value]
    for item in values[period:]:
        value = item * alpha + value * (1 - alpha)
        result.append(value)
    return result

def rsi(values, period=14):
    if len(values) <= period:
        return 50
    gains, losses = 0, 0
    for i in range(len(values) - period, len(values)):
        change = values[i] - values[i - 1]
        if change > 0:
            gains += change
        else:
            losses -= change
    if losses == 0:
        return 100
    return 100 - 100 / (1 + gains / max(losses, 1e-12))

def analyse(symbol, ticker, candles):
    closes = [float(c[4]) for c in candles]
    volumes = [float(c[5]) for c in candles]

    fast = ema(closes, 12)
    slow = ema(closes, 26)
    signal = ema([a - b for a, b in zip(fast[-len(slow):], slow)], 9)

    e9 = ema(closes, 9)
    e21 = ema(closes, 21)
    momentum = rsi(closes)

    bull = 0
    bear = 0

    if e9[-1] > e21[-1]:
        bull += 30
    else:
        bear += 30

    if 52 <= momentum <= 70:
        bull += 25
    elif 30 <= momentum <= 48:
        bear += 25

    macd_diff = fast[-1] - slow[-1]
    if signal and macd_diff > signal[-1]:
        bull += 25
    else:
        bear += 25

    if closes[-1] > e21[-1]:
        bull += 15
    else:
        bear += 15

    avg_volume = sum(volumes[-21:-1]) / max(1, len(volumes[-21:-1]))
    if volumes[-1] >= avg_volume:
        if bull > bear:
            bull += 5
        elif bear > bull:
            bear += 5

    side = "WAIT"
    score = max(bull, bear)
    if bull >= 70 and bull > bear:
        side = "CALL"
    elif bear >= 70 and bear > bull:
        side = "PUT"

    return {
        "symbol": symbol,
        "last": closes[-1],
        "change": float(ticker["priceChangePercent"]),
        "rsi": momentum,
        "trend": "BULL" if e9[-1] > e21[-1] else "BEAR",
        "macd": macd_diff - (signal[-1] if signal else 0),
        "score": score,
        "side": side
    }

def main():
    tickers = api("/ticker/24hr")
    selected = [
        t for t in tickers
        if t["symbol"].endswith("USDT")
        and not any(x in t["symbol"] for x in ("UPUSDT", "DOWNUSDT", "BULLUSDT", "BEARUSDT"))
    ]
    selected.sort(key=lambda x: float(x["quoteVolume"]), reverse=True)
    selected = selected[:LIMIT]

    output = {}
    errors = []

    for timeframe in TIMEFRAMES:
        rows = []
        for ticker in selected:
            symbol = ticker["symbol"]
            try:
                candles = api(
                    f"/klines?symbol={symbol}&interval={timeframe}&limit=100"
                )
                rows.append(analyse(symbol, ticker, candles))
                time.sleep(0.08)
            except Exception as exc:
                errors.append(f"{symbol}/{timeframe}: {exc}")

        rows.sort(key=lambda x: x["score"], reverse=True)
        output[timeframe] = rows

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Binance public market data",
        "timeframes": output,
        "errors": errors[:20]
    }

    os.makedirs("data", exist_ok=True)
    with open("data/market.json", "w") as file:
        json.dump(payload, file, separators=(",", ":"))

    history_path = "data/history.json"
    try:
        with open(history_path) as file:
            history = json.load(file)
        if not isinstance(history, list):
            history = []
    except (FileNotFoundError, json.JSONDecodeError):
        history = []

    for timeframe, rows in output.items():
        history.append({
            "generated_at": payload["generated_at"],
            "timeframe": timeframe,
            "signals": rows
        })

    history = history[-2000:]

    temporary = history_path + ".tmp"
    with open(temporary, "w") as file:
        json.dump(history, file, separators=(",", ":"))
    os.replace(temporary, history_path)

    print("Cloud scan completed.")
    print("Persistent history records:", len(history))
    print("Timeframes:", ", ".join(TIMEFRAMES))
    print("Markets per timeframe:", LIMIT)
    print("Errors:", len(errors))

if __name__ == "__main__":
    main()
