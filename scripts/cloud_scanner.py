import json
import os
import time
import urllib.request

# AI_CLOUD_RETRY_ACTIVE_V2
import time as _atbp_retry_time
import urllib.error as _atbp_retry_error
import email.utils as _atbp_email_utils

_atbp_raw_urlopen = urllib.request.urlopen

def _atbp_retry_urlopen(url, *args, **kwargs):
    attempts = 4
    retry_codes = {418, 429, 500, 502, 503, 504}
    last_error = None

    for attempt in range(attempts):
        try:
            return _atbp_raw_urlopen(url, *args, **kwargs)
        except _atbp_retry_error.HTTPError as exc:
            last_error = exc
            if exc.code not in retry_codes:
                raise
            retry_after = exc.headers.get("Retry-After", "")
            delay = None
            try:
                delay = float(retry_after)
            except (ValueError, TypeError):
                try:
                    dt = _atbp_email_utils.parsedate_to_datetime(retry_after)
                    delay = dt.timestamp() - _atbp_retry_time.time()
                except Exception:
                    pass
            if delay is None or delay <= 0:
                delay = 2 ** attempt
            delay = min(30, max(1, delay))
        except ( _atbp_retry_error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            delay = min(20, 2 ** attempt)

        if attempt < attempts - 1:
            _atbp_retry_time.sleep(delay)

    raise RuntimeError(
        f"Binance request failed after {attempts} attempts: {last_error}"
    ) from last_error

urllib.request.urlopen = _atbp_retry_urlopen


# AI_CLOUD_RELIABILITY_V1
import time as _reliability_time
import json as _reliability_json
import urllib.error as _reliability_error

def reliable_json_request(url, timeout=20, attempts=4):
    last_error = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as response:
                payload = response.read()
            return _reliability_json.loads(payload.decode("utf-8"))
        except _reliability_error.HTTPError as exc:
            last_error = exc
            if exc.code not in (418, 429, 500, 502, 503, 504):
                raise
            retry_after = exc.headers.get("Retry-After", "")
            try:
                delay = min(30, max(1, float(retry_after)))
            except (ValueError, TypeError):
                delay = min(20, 2 ** attempt)
        except (
            _reliability_error.URLError,
            TimeoutError,
            OSError,
            _reliability_json.JSONDecodeError
        ) as exc:
            last_error = exc
            delay = min(20, 2 ** attempt)
        if attempt < attempts - 1:
            _reliability_time.sleep(delay)
    raise RuntimeError(
        f"Market request failed after {attempts} attempts: {last_error}"
    )

def atomic_json_write(path, payload):
    import os
    from pathlib import Path
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        _reliability_json.dump(payload, handle, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, target)

from datetime import datetime, timezone, timedelta

BASES = [
    "https://data-api.binance.vision/api/v3",
    "https://api.binance.com/api/v3",
    "https://api1.binance.com/api/v3",
]

TIMEFRAMES = ["5m", "15m", "1h", "4h"]
LIMIT = 20

def api(path):
    failures = []
    for base in BASES:
        req = urllib.request.Request(
            base + path,
            headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"}
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as exc:
            failures.append(f"{base}: HTTP {exc.code}")
            if exc.code not in (403, 451, 418, 429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            failures.append(f"{base}: {exc}")
    raise RuntimeError("All Binance market-data endpoints failed: " + " | ".join(failures))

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
    volume_ratio = volumes[-1] / avg_volume if avg_volume else 0
    volume_spike = volume_ratio >= 1.8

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

    true_ranges = []
    for i in range(1, len(candles)):
        high = float(candles[i][2])
        low = float(candles[i][3])
        previous_close = float(candles[i - 1][4])
        true_ranges.append(max(
            high - low,
            abs(high - previous_close),
            abs(low - previous_close)
        ))

    atr = sum(true_ranges[-14:]) / max(1, len(true_ranges[-14:]))
    last_price = closes[-1]
    stop_loss = None
    take_profit = None

    if side == "CALL":
        stop_loss = last_price - 1.5 * atr
        take_profit = last_price + 2.5 * atr
    elif side == "PUT":
        stop_loss = last_price + 1.5 * atr
        take_profit = last_price - 2.5 * atr

    atr_pct = atr / last_price * 100 if last_price else 0
    volatility = (
        "HIGH" if atr_pct >= 2.0 else
        "MEDIUM" if atr_pct >= 0.8 else
        "LOW"
    )

    return {
        "symbol": symbol,
        "last": last_price,
        "change": float(ticker["priceChangePercent"]),
        "rsi": momentum,
        "trend": "BULL" if e9[-1] > e21[-1] else "BEAR",
        "macd": macd_diff - (signal[-1] if signal else 0),
        "score": score,
        "side": side,
        "atr": round(atr, 10),
        "atr_pct": round(atr_pct, 4),
        "volatility": volatility,
        "stop_loss": round(stop_loss, 10) if stop_loss is not None else None,
        "take_profit": round(take_profit, 10) if take_profit is not None else None,
        "risk_reward": round(2.5 / 1.5, 2) if side in ("CALL", "PUT") else None,
        "volume_ratio": round(volume_ratio, 3),
        "volume_spike": volume_spike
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

    weights = {"5m": 1, "15m": 2, "1h": 3, "4h": 4}
    symbols = sorted({
        row["symbol"]
        for timeframe_rows in output.values()
        for row in timeframe_rows
    })

    confluence = []
    for symbol in symbols:
        frames = {}
        for timeframe in TIMEFRAMES:
            match = next(
                (row for row in output.get(timeframe, [])
                 if row["symbol"] == symbol),
                None
            )
            if match:
                frames[timeframe] = match

        available = [
            (tf, row) for tf, row in frames.items()
            if row.get("trend") in ("BULL", "BEAR")
        ]
        if not available:
            continue

        total_weight = sum(weights[tf] for tf, _ in available)
        bull_weight = sum(
            weights[tf] for tf, row in available
            if row["trend"] == "BULL"
        )
        bear_weight = total_weight - bull_weight

        direction = "CALL" if bull_weight > bear_weight else (
            "PUT" if bear_weight > bull_weight else "WAIT"
        )
        winning_weight = max(bull_weight, bear_weight)
        agreement = winning_weight / total_weight * 100 if total_weight else 0

        active_count = sum(
            1 for _, row in available
            if row.get("side") == direction and direction != "WAIT"
        )

        final_side = (
            direction
            if agreement >= 75 and active_count >= 2
            else "WAIT"
        )

        btc_row = next(
            (row for row in output.get("1h", [])
             if row["symbol"] == "BTCUSDT"),
            None
        )
        btc_bias = (
            "CALL" if btc_row and btc_row["trend"] == "BULL"
            else "PUT" if btc_row
            else "NEUTRAL"
        )

        btc_filter = (
            "ALIGNED" if final_side == btc_bias and final_side != "WAIT"
            else "OPPOSED" if final_side != "WAIT" and btc_bias != "NEUTRAL"
                 and final_side != btc_bias
            else "NEUTRAL"
        )

        average_score = (
            sum(row["score"] for _, row in available) / len(available)
            if available else 0
        )
        average_volume = (
            sum(row.get("volume_ratio", 0) for _, row in available)
            / len(available)
            if available else 0
        )
        volume_bonus = min(10, max(0, (average_volume - 1) * 10))
        quality_score = min(
            100,
            round(agreement * 0.65 + average_score * 0.30 + volume_bonus * 0.5, 1)
        )

        filtered_side = (
            "WAIT" if btc_filter == "OPPOSED" else final_side
        )

        confluence.append({
            "symbol": symbol,
            "side": final_side,
            "filtered_side": filtered_side,
            "directional_bias": direction,
            "btc_bias": btc_bias,
            "btc_filter": btc_filter,
            "quality_score": quality_score,
            "average_volume_ratio": round(average_volume, 3),
            "agreement": round(agreement, 2),
            "active_timeframe_signals": active_count,
            "timeframes_available": len(available),
            "timeframe_trends": {
                tf: row["trend"] for tf, row in available
            },
            "timeframe_signals": {
                tf: row["side"] for tf, row in available
            },
            "weighting": weights
        })

    confluence.sort(
        key=lambda row: (
            row["filtered_side"] != "WAIT",
            row["quality_score"],
            row["agreement"]
        ),
        reverse=True
    )

    regime = {}
    for timeframe in TIMEFRAMES:
        frame_rows = output.get(timeframe, [])
        valid = [row for row in frame_rows if row.get("trend") in ("BULL", "BEAR")]
        bulls = sum(row["trend"] == "BULL" for row in valid)
        bears = sum(row["trend"] == "BEAR" for row in valid)
        count = len(valid)
        bull_ratio = bulls / count if count else 0
        bear_ratio = bears / count if count else 0
        atr_values = [row.get("atr_pct", 0) for row in valid]
        avg_atr = sum(atr_values) / len(atr_values) if atr_values else 0

        label = (
            "BULL TREND" if bull_ratio >= 0.65
            else "BEAR TREND" if bear_ratio >= 0.65
            else "RANGE / MIXED"
        )
        volatility = (
            "HIGH" if avg_atr >= 2.0
            else "MEDIUM" if avg_atr >= 0.8
            else "LOW"
        )

        regime[timeframe] = {
            "regime": label,
            "volatility": volatility,
            "average_atr_pct": round(avg_atr, 4),
            "bullish_markets": bulls,
            "bearish_markets": bears,
            "markets": count
        }

    btc_1h = next(
        (row for row in output.get("1h", [])
         if row["symbol"] == "BTCUSDT"),
        None
    )

    intelligence = {
        "market_regime": regime,
        "btc": {
            "symbol": "BTCUSDT",
            "trend_1h": btc_1h["trend"] if btc_1h else "UNAVAILABLE",
            "signal_1h": btc_1h["side"] if btc_1h else "WAIT",
            "price": btc_1h["last"] if btc_1h else None
        },
        "api_health": {
            "status": "DEGRADED" if errors else "HEALTHY",
            "errors": len(errors),
            "markets_requested": len(selected),
            "markets_scanned": {
                timeframe: len(output.get(timeframe, []))
                for timeframe in TIMEFRAMES
            }
        }
    }

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Binance public market data",
        "timeframes": output,
        "confluence": confluence,
        "intelligence": intelligence,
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

    now = datetime.now(timezone.utc)
    horizons = {"5m": 15, "15m": 45, "1h": 180, "4h": 720}
    latest_prices = {t["symbol"]: float(t["lastPrice"]) for t in selected}

    for record in history:
        timeframe = record.get("timeframe")
        minutes = horizons.get(timeframe)
        if not minutes:
            continue

        try:
            created = datetime.fromisoformat(
                record["generated_at"].replace("Z", "+00:00")
            )
        except (ValueError, KeyError, TypeError):
            continue

        if (now - created) < timedelta(minutes=minutes):
            continue

        for signal in record.get("signals", []):
            if signal.get("outcome") is not None:
                continue

            side = signal.get("side")
            symbol = signal.get("symbol")
            entry = float(signal.get("last", 0) or 0)
            current = latest_prices.get(symbol)

            if side not in ("CALL", "PUT") or not entry or not current:
                continue

            raw_return = (current - entry) / entry * 100
            directional_return = raw_return if side == "CALL" else -raw_return
            net_return = directional_return - 0.20

            signal["outcome"] = {
                "result": "WIN" if net_return > 0 else "LOSS",
                "return_pct": round(net_return, 5),
                "evaluated_price": current,
                "evaluated_at": now.isoformat(),
                "horizon_minutes": minutes
            }

    history = history[-2000:]

    performance = {}
    for timeframe in TIMEFRAMES:
        evaluated = [
            signal
            for record in history
            if record.get("timeframe") == timeframe
            for signal in record.get("signals", [])
            if signal.get("outcome") is not None
        ]

        wins = sum(
            1 for signal in evaluated
            if signal["outcome"]["result"] == "WIN"
        )
        returns = [
            signal["outcome"]["return_pct"]
            for signal in evaluated
        ]

        performance[timeframe] = {
            "evaluated": len(evaluated),
            "wins": wins,
            "losses": len(evaluated) - wins,
            "win_rate": round(wins / len(evaluated) * 100, 2) if evaluated else None,
            "average_return_pct": round(sum(returns) / len(returns), 5) if returns else None
        }

    performance_payload = {
        "generated_at": now.isoformat(),
        "method": "Directional price comparison after fixed evaluation horizon; includes estimated 0.20% round-trip cost.",
        "timeframes": performance
    }

    with open("data/performance.json.tmp", "w") as file:
        json.dump(performance_payload, file, separators=(",", ":"))
    os.replace("data/performance.json.tmp", "data/performance.json")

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


# AI_BRAIN_ADVANCED_MARKET_INTELLIGENCE
def ai_brain_market_intelligence(candles):
    """Return transparent, deterministic market context from OHLCV candles."""
    try:
        if not isinstance(candles, (list, tuple)) or len(candles) < 30:
            return {"available": False, "reason": "insufficient_candles"}

        def value(c, key, index):
            if isinstance(c, dict):
                return float(c[key])
            return float(c[index])

        high = [value(c, "high", 2) for c in candles]
        low = [value(c, "low", 3) for c in candles]
        close = [value(c, "close", 4) for c in candles]
        volume = [value(c, "volume", 5) for c in candles]

        if any(not all(map(lambda x: x == x and abs(x) != float("inf"), row))
               for row in (high, low, close, volume)):
            return {"available": False, "reason": "invalid_ohlcv"}

        if any(x <= 0 for x in close) or any(h < l for h, l in zip(high, low)):
            return {"available": False, "reason": "invalid_ohlc_values"}

        tr = []
        for i in range(1, len(close)):
            tr.append(max(
                high[i] - low[i],
                abs(high[i] - close[i-1]),
                abs(low[i] - close[i-1])
            ))

        atr_period = 14
        atr = sum(tr[-atr_period:]) / min(atr_period, len(tr))
        last = close[-1]
        atr_pct = atr / last * 100 if last else 0

        def mean(values):
            return sum(values) / len(values) if values else 0

        def ema(values, period):
            alpha = 2 / (period + 1)
            result = values[0]
            for x in values[1:]:
                result = alpha * x + (1 - alpha) * result
            return result

        ema20 = ema(close[-min(len(close), 100):], 20)
        ema50 = ema(close[-min(len(close), 200):], 50)

        changes = [
            (close[i] / close[i-1] - 1) * 100
            for i in range(1, len(close))
        ]
        returns = changes[-20:]
        realized_vol = (
            mean([(x - mean(returns)) ** 2 for x in returns]) ** 0.5
            if returns else 0
        )

        avg_volume = mean(volume[-20:])
        volume_ratio = volume[-1] / avg_volume if avg_volume > 0 else None

        direction = (
            "BULLISH" if last > ema20 > ema50 else
            "BEARISH" if last < ema20 < ema50 else
            "MIXED"
        )

        efficiency_period = min(20, len(close) - 1)
        net_move = abs(close[-1] - close[-1-efficiency_period])
        path_move = sum(
            abs(close[i] - close[i-1])
            for i in range(len(close)-efficiency_period, len(close))
        )
        efficiency = net_move / path_move if path_move else 0

        regime = (
            "HIGH_VOLATILITY" if atr_pct >= 2.5 else
            "LOW_VOLATILITY" if atr_pct <= 0.5 else
            "NORMAL_VOLATILITY"
        )

        return {
            "available": True,
            "trend": direction,
            "regime": regime,
            "atr": round(atr, 10),
            "atr_pct": round(atr_pct, 4),
            "realized_volatility_pct": round(realized_vol, 4),
            "trend_efficiency": round(efficiency, 4),
            "volume_ratio": round(volume_ratio, 4) if volume_ratio is not None else None,
            "ema20": round(ema20, 10),
            "ema50": round(ema50, 10),
            "risk_reference": {
                "long_stop": round(last - 1.5 * atr, 10),
                "long_target": round(last + 2.0 * atr, 10),
                "short_stop": round(last + 1.5 * atr, 10),
                "short_target": round(last - 2.0 * atr, 10)
            },
            "method": "EMA20_EMA50_ATR14_REALIZED_VOL20"
        }
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError):
        return {"available": False, "reason": "calculation_error"}
