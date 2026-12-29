import os, sqlite3
from datetime import datetime, timezone
from typing import Optional

import ccxt
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "data")
DB_PATH = os.path.join(DATA_DIR, "brain.db")
os.makedirs(DATA_DIR, exist_ok=True)

app = FastAPI(title="AI Trading Brain Pro", version="0.1.0")
app.mount("/static", StaticFiles(directory=os.path.join(ROOT, "static")), name="static")
public_exchange = ccxt.binance({"enableRateLimit": True, "timeout": 20000})
private_exchange = None
account_market = None


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


with connect_db() as conn:
    conn.execute("""CREATE TABLE IF NOT EXISTS signals (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        symbol TEXT NOT NULL, timeframe TEXT NOT NULL, direction TEXT NOT NULL,
        confidence REAL NOT NULL, entry REAL NOT NULL, stop_loss REAL NOT NULL,
        target1 REAL NOT NULL, target2 REAL NOT NULL, target3 REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'OPEN', result_pct REAL,
        reason TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS paper_trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        symbol TEXT NOT NULL, side TEXT NOT NULL, quantity REAL NOT NULL,
        reference_price REAL NOT NULL, status TEXT NOT NULL DEFAULT 'OPEN')""")


class ConnectRequest(BaseModel):
    api_key: str = Field(min_length=8, max_length=256)
    secret: str = Field(min_length=8, max_length=256)
    market: str = "spot"


class PaperRequest(BaseModel):
    symbol: str = Field(min_length=3, max_length=30)
    side: str
    quantity: float = Field(gt=0, le=1_000_000)


class SettleRequest(BaseModel):
    signal_id: int
    status: str
    result_pct: float


def ema(values, period):
    return float(pd_ema(values, period)[-1])


def pd_ema(values, period):
    alpha = 2.0 / (period + 1)
    out = np.empty(len(values), dtype=float)
    out[0] = values[0]
    for i in range(1, len(values)):
        out[i] = alpha * values[i] + (1 - alpha) * out[i - 1]
    return out


def analyze_symbol(symbol: str, timeframe: str):
    rows = public_exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=150)
    if len(rows) < 60:
        raise ValueError("Not enough candles")
    close = np.asarray([r[4] for r in rows], dtype=float)
    high = np.asarray([r[2] for r in rows], dtype=float)
    low = np.asarray([r[3] for r in rows], dtype=float)
    delta = np.diff(close)
    gains = np.maximum(delta, 0)
    losses = np.maximum(-delta, 0)
    avg_gain = float(np.mean(gains[-14:]))
    avg_loss = float(np.mean(losses[-14:]))
    rsi = 100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    prev_close = close[:-1]
    tr = np.maximum(high[1:] - low[1:], np.maximum(np.abs(high[1:] - prev_close), np.abs(low[1:] - prev_close)))
    atr = float(np.mean(tr[-14:]))
    e9, e21, e50 = pd_ema(close, 9)[-1], pd_ema(close, 21)[-1], pd_ema(close, 50)[-1]
    score, reasons = 0, []
    if e9 > e21:
        score += 25; reasons.append("EMA9 above EMA21")
    else:
        score -= 25; reasons.append("EMA9 below EMA21")
    if e21 > e50:
        score += 20; reasons.append("EMA21 above EMA50")
    else:
        score -= 20; reasons.append("EMA21 below EMA50")
    if rsi >= 55:
        score += 20; reasons.append("RSI momentum positive")
    elif rsi <= 45:
        score -= 20; reasons.append("RSI momentum negative")
    else:
        reasons.append("RSI neutral")
    if close[-1] > close[-2]:
        score += 10; reasons.append("Latest candle rising")
    else:
        score -= 10; reasons.append("Latest candle falling")
    direction = "BUY" if score >= 35 else "SELL" if score <= -35 else "WAIT"
    confidence = 0.0 if direction == "WAIT" else min(90.0, 50.0 + abs(score) * 0.45)
    price = float(close[-1])
    risk = max(atr * 1.5, price * 0.003)
    if direction == "BUY":
        sl, t1, t2, t3 = price-risk, price+risk, price+2*risk, price+3*risk
    elif direction == "SELL":
        sl, t1, t2, t3 = price+risk, price-risk, price-2*risk, price-3*risk
    else:
        sl = t1 = t2 = t3 = 0.0
    return {"symbol": symbol, "timeframe": timeframe, "direction": direction,
            "confidence": round(confidence, 1), "entry": price, "stop_loss": sl,
            "target1": t1, "target2": t2, "target3": t3,
            "rsi": round(rsi, 2), "atr": atr, "reason": "; ".join(reasons)}


@app.get("/")
def index():
    return FileResponse(os.path.join(ROOT, "static", "index.html"))


@app.get("/api/health")
def health():
    return {"ok": True, "market_data": "Binance public API", "database": "SQLite ready"}


@app.get("/api/status")
def status():
    return {"account_connected": private_exchange is not None,
            "market": account_market, "mode": "PAPER", "live_trading": False,
            "message": "Live order execution is not enabled in this starter release."}


@app.get("/api/scan")
def scan(timeframe: str = "15m", limit: int = 15):
    if timeframe not in {"5m", "15m", "1h", "4h", "1d"}:
        raise HTTPException(400, "Unsupported timeframe")
    limit = max(1, min(limit, 30))
    try:
        tickers = public_exchange.fetch_tickers()
        pairs = [(s, t) for s, t in tickers.items()
                 if s.endswith("/USDT") and t.get("quoteVolume") is not None]
        pairs.sort(key=lambda item: float(item[1].get("quoteVolume") or 0), reverse=True)
        results = []
        for symbol, _ in pairs[:limit]:
            try:
                item = analyze_symbol(symbol, timeframe)
                results.append(item)
                if item["direction"] != "WAIT":
                    with connect_db() as conn:
                        conn.execute("""INSERT INTO signals
                            (created_at,symbol,timeframe,direction,confidence,entry,stop_loss,target1,target2,target3,reason)
                            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                            (datetime.now(timezone.utc).isoformat(), symbol, timeframe,
                             item["direction"], item["confidence"], item["entry"], item["stop_loss"],
                             item["target1"], item["target2"], item["target3"], item["reason"]))
            except Exception:
                continue
        results.sort(key=lambda x: x["confidence"], reverse=True)
        return {"scanned": len(results), "signals": results,
                "updated_at": datetime.now(timezone.utc).isoformat()}
    except Exception as exc:
        raise HTTPException(503, f"Binance market data unavailable: {exc}")


@app.post("/api/connect")
def connect_account(data: ConnectRequest):
    global private_exchange, account_market
    if data.market not in {"spot", "future"}:
        raise HTTPException(400, "Market must be spot or future")
    try:
        candidate = ccxt.binance({"apiKey": data.api_key, "secret": data.secret,
                                  "enableRateLimit": True, "timeout": 20000,
                                  "options": {"defaultType": data.market}})
        candidate.fetch_balance()
        private_exchange, account_market = candidate, data.market
        return {"connected": True, "market": account_market,
                "message": "Account connected for balance viewing. No orders can be placed."}
    except Exception as exc:
        raise HTTPException(400, f"Binance connection failed: {exc}")


@app.get("/api/account")
def account_balance():
    if private_exchange is None:
        raise HTTPException(400, "Connect a Binance account first")
    try:
        balance = private_exchange.fetch_balance()
        assets = [{"asset": asset, "total": total,
                   "free": balance.get("free", {}).get(asset, 0)}
                  for asset, total in balance.get("total", {}).items() if total and total > 0]
        return {"assets": assets[:50]}
    except Exception as exc:
        raise HTTPException(503, str(exc))


@app.post("/api/paper")
def paper_trade(data: PaperRequest):
    side = data.side.upper()
    if side not in {"BUY", "SELL"}:
        raise HTTPException(400, "Side must be BUY or SELL")
    try:
        symbol = data.symbol.upper().replace(" ", "")
        ticker = public_exchange.fetch_ticker(symbol)
        price = float(ticker["last"])
        with connect_db() as conn:
            cur = conn.execute("""INSERT INTO paper_trades
                (created_at,symbol,side,quantity,reference_price)
                VALUES(?,?,?,?,?)""",
                (datetime.now(timezone.utc).isoformat(), symbol, side, data.quantity, price))
            trade_id = cur.lastrowid
        return {"id": trade_id, "mode": "PAPER", "symbol": symbol,
                "side": side, "quantity": data.quantity, "reference_price": price,
                "status": "OPEN", "note": "Simulated record only; no exchange order was sent."}
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/history")
def history():
    with connect_db() as conn:
        signals = [dict(row) for row in conn.execute("SELECT * FROM signals ORDER BY id DESC LIMIT 200")]
        trades = [dict(row) for row in conn.execute("SELECT * FROM paper_trades ORDER BY id DESC LIMIT 100")]
    wins = sum(1 for row in signals if row["status"] == "WIN")
    losses = sum(1 for row in signals if row["status"] == "LOSS")
    settled = wins + losses
    return {"signals": signals, "paper_trades": trades, "wins": wins,
            "losses": losses, "settled": settled,
            "accuracy": round(wins * 100 / settled, 2) if settled else None}


@app.post("/api/settle")
def settle_signal(data: SettleRequest):
    state = data.status.upper()
    if state not in {"WIN", "LOSS", "BREAKEVEN"}:
        raise HTTPException(400, "Status must be WIN, LOSS or BREAKEVEN")
    with connect_db() as conn:
        cur = conn.execute("UPDATE signals SET status=?, result_pct=? WHERE id=? AND status='OPEN'",
                           (state, data.result_pct, data.signal_id))
        if cur.rowcount != 1:
            raise HTTPException(404, "Open signal not found")
    return {"updated": True, "signal_id": data.signal_id, "status": state}


@app.post("/api/live")
def live_locked():
    raise HTTPException(403, "Live trading is disabled in this release. Add tested exchange-side protective orders and explicit risk controls before enabling real orders.")
