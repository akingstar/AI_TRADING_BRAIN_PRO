import json
import time
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
HISTORY = DATA / "outcome_history.json"
HORIZONS = {"5m": 3, "15m": 3, "1h": 3, "4h": 2}
MAX_RECORDS = 5000
ROUND_TRIP_COST_PERCENT = 0.20

def load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default

def save(path, obj):
    path.write_text(json.dumps(obj, indent=2))

def get_klines(symbol, tf, limit):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={tf}&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

data = load(MARKET, {})
intel = data.get("market_intelligence", {}).get("results", {})
quality = data.get("signal_quality", {}).get("results", {})
old = load(HISTORY, {"records": []})
records = old.get("records", []) if isinstance(old, dict) else []
known = {x.get("id") for x in records if isinstance(x, dict)}

added = 0
evaluated = 0
for symbol, frames in intel.items():
    for tf, bars in frames.items():
        if tf not in HORIZONS or not isinstance(bars, dict):
            continue
        side = bars.get("trend")
        if side not in ("BULLISH", "BEARISH"):
            continue
        price = bars.get("price")
        candle_time = bars.get("candle_time")
        if not price or candle_time is None:
            continue
        grade = quality.get(symbol, {}).get("grade", "UNKNOWN")
        sid = f"{symbol}|{tf}|{side}|{candle_time}"
        if sid in known:
            continue
        records.append({
            "id": sid,
            "symbol": symbol,
            "timeframe": tf,
            "direction": side,
            "entry_reference": float(price),
            "signal_candle_time": int(candle_time),
            "horizon_candles": HORIZONS[tf],
            "grade": grade,
            "status": "PENDING",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        known.add(sid)
        added += 1

pending = [x for x in records if x.get("status") == "PENDING"]
cache = {}

for item in pending:
    symbol, tf = item["symbol"], item["timeframe"]
    try:
        key = (symbol, tf)
        if key not in cache:
            cache[key] = get_klines(symbol, tf, 100)
            time.sleep(0.12)
        candles = cache[key]
        entry_time = item["signal_candle_time"]
        future = [
            c for c in candles
            if int(c[0]) > entry_time and int(c[6]) < int(time.time() * 1000)
        ]
        needed = item["horizon_candles"]
        if len(future) < needed:
            continue
        exit_price = float(future[needed - 1][4])
        entry = item["entry_reference"]
        move = (exit_price / entry - 1) * 100
        if item["direction"] == "BEARISH":
            move *= -1
        item["exit_reference"] = exit_price
        item["directional_return_percent"] = round(move, 5)
        item["outcome"] = "WIN" if move > 0 else "LOSS" if move < 0 else "DRAW"
        item["status"] = "EVALUATED"
        item["evaluated_at"] = datetime.now(timezone.utc).isoformat()
        evaluated += 1
    except Exception as exc:
        item["last_error"] = str(exc)[:150]

records = records[-MAX_RECORDS:]
completed = sorted(
    (x for x in records if x.get("status") == "EVALUATED"),
    key=lambda x: (
        int(x.get("signal_candle_time", 0)),
        str(x.get("symbol", "")),
        str(x.get("timeframe", ""))
    )
)

for item in completed:
    gross = float(item.get("directional_return_percent", 0))
    net = gross - ROUND_TRIP_COST_PERCENT
    item["estimated_cost_percent"] = ROUND_TRIP_COST_PERCENT
    item["net_return_percent"] = round(net, 5)
    item["net_outcome"] = "WIN" if net > 0 else "LOSS" if net < 0 else "DRAW"

def wilson_interval(wins, total):
    if total <= 0:
        return None, None
    z = 1.96
    rate = wins / total
    denominator = 1 + z * z / total
    center = rate + z * z / (2 * total)
    margin = z * ((rate * (1 - rate) / total + z * z / (4 * total * total)) ** 0.5)
    return (
        round(max(0, (center - margin) / denominator) * 100, 2),
        round(min(1, (center + margin) / denominator) * 100, 2)
    )

def net_summary(rows):
    wins = sum(x.get("net_outcome") == "WIN" for x in rows)
    losses = sum(x.get("net_outcome") == "LOSS" for x in rows)
    draws = sum(x.get("net_outcome") == "DRAW" for x in rows)
    decided = wins + losses
    confidence_low, confidence_high = wilson_interval(wins, decided)
    values = [float(x.get("net_return_percent", 0)) for x in rows]
    positive_total = sum(x for x in values if x > 0)
    negative_total = abs(sum(x for x in values if x < 0))
    profit_factor = round(positive_total / negative_total, 3) if negative_total else None
    winning_values = [x for x in values if x > 0]
    losing_values = [x for x in values if x < 0]
    average_win = sum(winning_values) / len(winning_values) if winning_values else None
    average_loss = sum(losing_values) / len(losing_values) if losing_values else None
    payoff_ratio = round(average_win / abs(average_loss), 3) if average_win is not None and average_loss is not None and average_loss else None
    break_even = round(abs(average_loss) / (average_win + abs(average_loss)) * 100, 2) if average_win is not None and average_loss is not None and average_win + abs(average_loss) else None
    equity = peak = 100.0
    max_drawdown = 0.0
    loss_streak = max_loss_streak = 0
    for row in rows:
        value = float(row.get("net_return_percent", 0))
        equity *= max(0.0, 1.0 + value / 100.0)
        peak = max(peak, equity)
        drawdown = ((peak - equity) / peak * 100.0) if peak > 0 else 0.0
        max_drawdown = max(max_drawdown, drawdown)
        if value < 0:
            loss_streak += 1
            max_loss_streak = max(max_loss_streak, loss_streak)
        elif value > 0:
            loss_streak = 0
    return {
        "net_wins": wins,
        "net_losses": losses,
        "net_draws": draws,
        "net_accuracy_percent": round(wins / decided * 100, 2) if decided else None,
        "net_accuracy_95ci_low": confidence_low,
        "net_accuracy_95ci_high": confidence_high,
        "average_net_return_percent": round(sum(values) / len(values), 5) if values else None,
        "average_net_win_percent": round(average_win, 5) if average_win is not None else None,
        "average_net_loss_percent": round(average_loss, 5) if average_loss is not None else None,
        "net_payoff_ratio": payoff_ratio,
        "net_break_even_win_rate_percent": break_even,
        "net_max_drawdown_percent": round(max_drawdown, 5) if rows else None,
        "net_drawdown_method": "equal_weight_compounded_trade_sequence",
        "net_max_consecutive_losses": max_loss_streak if rows else None,
        "net_profit_factor": profit_factor
    }
wins = sum(x.get("outcome") == "WIN" for x in completed)
losses = sum(x.get("outcome") == "LOSS" for x in completed)
draws = sum(x.get("outcome") == "DRAW" for x in completed)
decided = wins + losses
accuracy = round(wins / decided * 100, 2) if decided else None
overall_net = net_summary(completed)

by_tf = {}
by_grade = {}
for group_key, target in (
    ("timeframe", by_tf),
    ("grade", by_grade)
):
    groups = {}
    for item in completed:
        groups.setdefault(str(item.get(group_key, "UNKNOWN")), []).append(item)
    for key, rows in groups.items():
        w = sum(x.get("outcome") == "WIN" for x in rows)
        l = sum(x.get("outcome") == "LOSS" for x in rows)
        n = w + l
        target[key] = {
            "evaluated": len(rows),
            "wins": w,
            "losses": l,
            "draws": len(rows) - n,
            "accuracy_percent": round(w / n * 100, 2) if n else None,
            **net_summary(rows)
        }

def summarize(rows):
    wins = sum(x.get("outcome") == "WIN" for x in rows)
    losses = sum(x.get("outcome") == "LOSS" for x in rows)
    draws = sum(x.get("outcome") == "DRAW" for x in rows)
    decided = wins + losses
    return {
        "evaluated": len(rows),
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "accuracy_percent": round(wins / decided * 100, 2) if decided else None,
        **net_summary(rows)
    }

asset_groups = {}
asset_tf_groups = {}
for item in completed:
    symbol = str(item.get("symbol", "UNKNOWN"))
    timeframe = str(item.get("timeframe", "UNKNOWN"))
    asset_groups.setdefault(symbol, []).append(item)
    asset_tf_groups.setdefault(symbol + "|" + timeframe, []).append(item)

by_asset = {key: summarize(rows) for key, rows in asset_groups.items()}
by_asset_timeframe = {key: summarize(rows) for key, rows in asset_tf_groups.items()}
direction_groups = {}
for item in completed:
    direction_groups.setdefault(str(item.get("direction", "UNKNOWN")), []).append(item)
by_direction = {key: summarize(rows) for key, rows in direction_groups.items()}
interval_ms = {"5m": 300000, "15m": 900000, "1h": 3600000, "4h": 14400000}
independent_groups = {}
for item in completed:
    key = (str(item.get("symbol", "UNKNOWN")), str(item.get("timeframe", "UNKNOWN")))
    independent_groups.setdefault(key, []).append(item)

independent_records = []
for (symbol, tf), rows in independent_groups.items():
    next_allowed = 0
    duration = interval_ms.get(tf, 0)
    for item in sorted(rows, key=lambda x: int(x.get("signal_candle_time", 0))):
        signal_time = int(item.get("signal_candle_time", 0))
        if signal_time < next_allowed:
            continue
        independent_records.append(item)
        next_allowed = signal_time + int(item.get("horizon_candles", HORIZONS.get(tf, 1))) * duration

independent_records.sort(key=lambda x: (
    int(x.get("signal_candle_time", 0)),
    str(x.get("symbol", "")),
    str(x.get("timeframe", ""))
))

edge_groups = {}
for item in independent_records:
    direction = str(item.get("direction", item.get("side", "UNKNOWN"))).upper()
    if direction in ("BULLISH", "BUY", "LONG"):
        direction = "CALL"
    elif direction in ("BEARISH", "SELL", "SHORT"):
        direction = "PUT"
    if direction not in ("CALL", "PUT"):
        continue
    key = "|".join((
        str(item.get("symbol", "UNKNOWN")),
        str(item.get("timeframe", "UNKNOWN")),
        direction
    ))
    edge_groups.setdefault(key, []).append(item)

def classify_edge(summary, decisive):
    if decisive < 30:
        return "LIMITED_SAMPLE"
    low = summary.get("net_accuracy_95ci_low")
    high = summary.get("net_accuracy_95ci_high")
    breakeven = summary.get("net_break_even_win_rate_percent")
    expectancy = summary.get("average_net_return_percent")
    if low is not None and breakeven is not None and expectancy is not None:
        if low > breakeven and expectancy > 0:
            return "POSITIVE_EDGE_EVIDENCE"
    if high is not None and breakeven is not None and expectancy is not None:
        if high < breakeven and expectancy < 0:
            return "NEGATIVE_EDGE_EVIDENCE"
    return "NO_CONFIRMED_EDGE"


by_asset_timeframe_direction = {
    key: {
        **summarize(rows),
        "decisive_trades": sum(x.get("net_outcome") in ("WIN", "LOSS") for x in rows),
        "evidence_status": "SUPPORTED_SAMPLE" if sum(x.get("net_outcome") in ("WIN", "LOSS") for x in rows) >= 30 else "LIMITED_SAMPLE",
        "edge_assessment": classify_edge(summarize(rows), sum(x.get("net_outcome") in ("WIN", "LOSS") for x in rows)),
        "selection_method": "non_overlapping_per_asset_timeframe"
    }
    for key, rows in edge_groups.items()
}

independent_summary = {
    **summarize(independent_records),
    "selection_method": "greedy_chronological_non_overlapping_per_asset_timeframe",
    "excluded_overlapping_records": len(completed) - len(independent_records),
    "sample_status": "SUPPORTED_SAMPLE" if len(independent_records) >= 30 else "LIMITED_SAMPLE"
}

independent_direction_groups = {}
for item in independent_records:
    direction = str(item.get("direction", item.get("side", "UNKNOWN"))).upper()
    if direction in ("CALL", "BULLISH", "BUY"):
        direction = "CALL"
    elif direction in ("PUT", "BEARISH", "SELL"):
        direction = "PUT"
    else:
        continue
    independent_direction_groups.setdefault(direction, []).append(item)

independent_by_direction = {
    direction: {
        **summarize(rows),
        "sample_status": "SUPPORTED_SAMPLE" if len(rows) >= 30 else "LIMITED_SAMPLE"
    }
    for direction, rows in independent_direction_groups.items()
}
now_ms = int(time.time() * 1000)
recent_windows = {}
for label, days in (("30D", 30), ("90D", 90)):
    cutoff = now_ms - days * 24 * 60 * 60 * 1000
    valid_history = [
        row for row in independent_records
        if 0 < int(row.get("signal_candle_time", 0)) <= now_ms
    ]
    recent = [
        row for row in valid_history
        if cutoff <= int(row.get("signal_candle_time", 0))
    ]
    prior = [
        row for row in valid_history
        if int(row.get("signal_candle_time", 0)) < cutoff
    ]
    future_excluded = sum(
        int(row.get("signal_candle_time", 0)) > now_ms
        for row in independent_records
    )
    recent_summary = summarize(recent)
    prior_summary = summarize(prior)

    def comparison_status(current, baseline, current_count, baseline_count):
        if current_count < 30 or baseline_count < 30 or current is None or baseline is None:
            return "INSUFFICIENT_SAMPLE"
        delta = float(current) - float(baseline)
        if delta >= 2:
            return "STRONGER"
        if delta <= -2:
            return "WEAKER"
        return "NEAR_BASELINE"

    recent_direction_groups = {}
    prior_direction_groups = {}

    for collection, destination in (
        (recent, recent_direction_groups),
        (prior, prior_direction_groups)
    ):
        for item in collection:
            direction = str(item.get("direction", item.get("side", "UNKNOWN"))).upper()
            if direction in ("CALL", "BULLISH", "BUY"):
                direction = "CALL"
            elif direction in ("PUT", "BEARISH", "SELL"):
                direction = "PUT"
            else:
                continue
            destination.setdefault(direction, []).append(item)

    recent_by_direction = {}
    for direction, rows in recent_direction_groups.items():
        current = summarize(rows)
        baseline_rows = prior_direction_groups.get(direction, [])
        baseline = summarize(baseline_rows)
        current_accuracy = current.get("net_accuracy_percent")
        baseline_accuracy = baseline.get("net_accuracy_percent")
        delta = (
            round(float(current_accuracy) - float(baseline_accuracy), 2)
            if current_accuracy is not None and baseline_accuracy is not None
            else None
        )
        recent_by_direction[direction] = {
            **current,
            "prior_period_net_accuracy_percent": baseline_accuracy,
            "prior_period_evaluated": baseline.get("evaluated", 0),
            "recent_sample_coverage_percent": round(100 * len(rows) / max(1, len(valid_history)), 2),
            "prior_sample_coverage_percent": round(100 * len(baseline_rows) / max(1, len(valid_history)), 2),
            "accuracy_delta_vs_prior_period_pp": delta,
            "comparison_status": comparison_status(
                current_accuracy, baseline_accuracy,
                len(rows), len(baseline_rows)
            ),
            "sample_status": "SUPPORTED_SAMPLE" if len(rows) >= 30 else "LIMITED_SAMPLE"
        }

    current_accuracy = recent_summary.get("net_accuracy_percent")
    baseline_accuracy = prior_summary.get("net_accuracy_percent")
    delta = (
        round(float(current_accuracy) - float(baseline_accuracy), 2)
        if current_accuracy is not None and baseline_accuracy is not None
        else None
    )

    recent_windows[label] = {
        **recent_summary,
        "window_days": days,
        "selection_method": "non_overlapping_per_asset_timeframe",
        "future_timestamp_records_excluded": future_excluded,
        "prior_period_net_accuracy_percent": baseline_accuracy,
        "prior_period_evaluated": prior_summary.get("evaluated", 0),
        "recent_sample_coverage_percent": round(100 * len(recent) / max(1, len(valid_history)), 2),
        "prior_sample_coverage_percent": round(100 * len(prior) / max(1, len(valid_history)), 2),
        "accuracy_delta_vs_prior_period_pp": delta,
        "comparison_status": comparison_status(
            current_accuracy, baseline_accuracy,
            len(recent), len(prior)
        ),
        "by_direction": recent_by_direction,
        "sample_status": "SUPPORTED_SAMPLE" if len(recent) >= 30 else "LIMITED_SAMPLE"
    }

report = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "method": "historical_close_to_close_directional_validation",
    "metrics_order": "chronological_signal_candle_time",
    "drawdown_method": "equal_weight_compounded_trade_sequence_from_100_unit_base",
    "records_total": len(records),
    "pending": sum(x.get("status") == "PENDING" for x in records),
    "evaluated": len(completed),
    "new_signals": added,
    "newly_evaluated": evaluated,
    "summary": {
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "accuracy_percent": accuracy,
        **overall_net
    },
    "estimated_round_trip_cost_percent": ROUND_TRIP_COST_PERCENT,
    "by_timeframe": by_tf,
    "by_grade": by_grade,
    "by_asset": by_asset,
    "by_asset_timeframe": by_asset_timeframe,
    "by_direction": by_direction,
    "by_asset_timeframe_direction": by_asset_timeframe_direction,
    "non_overlapping_validation": independent_summary,
    "independent_by_direction": independent_by_direction,
    "recent_windows": recent_windows,
    "records": records
}
save(HISTORY, report)
print(f"Outcome validation: {len(completed)} evaluated, {report['pending']} pending.")
