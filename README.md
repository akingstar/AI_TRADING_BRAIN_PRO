# AI Trading Brain Pro

A mobile-friendly Binance market scanner and paper-trading starter application.

## Features in this release
- Binance public market data via CCXT.
- Multi-pair USDT scanner and 5m, 15m, 1h, 4h, 1d timeframes.
- EMA 9/21/50, RSI and ATR-based indicative levels.
- Entry, stop-loss and three indicative targets.
- SQLite prediction and paper-trade history.
- Optional Binance account balance connection.
- Real order execution is intentionally disabled.

## Termux installation

```bash
pkg update -y
pkg install python -y
cd ~/AI_TRADING_BRAIN_PRO
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765` in the phone browser.

## Security
- Do not enable withdrawals on any Binance API key.
- Use read-only permissions for the account connection in this release.
- The API key and secret are held in server memory only and are not saved in SQLite. Do not expose this server to the public internet.

## Important limitations
This is a working starter build, not a profitable or validated trading system. The displayed confidence is a rule-based score, not a calibrated probability. Signals are not automatically settled against future candles yet, so accuracy remains blank until outcome settlement is implemented. The current paper-trade feature records simulated trade intents and reference prices; it is not a full fill/slippage simulator. Live trading is deliberately disabled: protective exchange-side stop-loss/take-profit orders, risk sizing, order reconciliation, emergency shutdown and extensive testnet validation are required before real-money automation.
