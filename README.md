# Binance Futures Testnet – Trading Bot

A clean, structured Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Features

- Place **MARKET**, **LIMIT**, and **STOP_MARKET** orders
- Supports **BUY** and **SELL** sides
- Full input validation with clear error messages
- Rotating file-based logging (DEBUG detail) + concise console output
- Separate API client, order logic, and validation layers
- No heavy SDK dependency – uses only `requests`

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, retries, error handling)
│   ├── orders.py          # Order placement + OrderResult dataclass
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Structured logging setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   ├── market_order.log   # Sample log – MARKET order
│   └── limit_order.log    # Sample log – LIMIT order
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Prerequisites

- Python 3.9+
- A [Binance Futures Testnet](https://testnet.binancefuture.com) account with API key/secret

### 2. Clone & install

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading-bot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure credentials

**Recommended – environment variables:**

```bash
export BINANCE_API_KEY=your_testnet_api_key
export BINANCE_API_SECRET=your_testnet_api_secret
```

Or pass them directly via `--api-key` / `--api-secret` flags (see examples below).

---

## How to Run

```
python cli.py --symbol SYMBOL --side BUY|SELL --type MARKET|LIMIT|STOP_MARKET \
              --quantity QTY [--price PRICE] [--stop-price STOP_PRICE]
```

### Examples

**Market BUY:**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

**Limit SELL:**
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 62000
```

**Stop-Market SELL (bonus order type):**
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET \
              --quantity 0.001 --stop-price 50000
```

**Dry-run (validates input, does not submit):**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --dry-run
```

**Verbose console output:**
```bash
python cli.py --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01 --log-level DEBUG
```

### Sample output

```
────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Quantity      : 0.001
────────────────────────────────────────────

────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────
✓ Order placed successfully
  Order ID      : 4389271845
  Client OID    : x-HNA5SWEGe7b9f3c12d4
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 57823.40
────────────────────────────────────────────
```

---

## Logging

All logs are written to `logs/trading_bot.log` (rotating, max 5 MB × 3 files).

| Level   | Where   | Content                                          |
|---------|---------|--------------------------------------------------|
| DEBUG   | File    | Full request params, raw API response body       |
| INFO    | File    | Order intent, accepted order IDs and status      |
| WARNING | Console | Validation warnings                              |
| ERROR   | Both    | API errors, network failures, unexpected issues  |

---

## Assumptions

- **Testnet only** – the base URL is hard-coded to `https://testnet.binancefuture.com`. Change `TESTNET_BASE_URL` in `bot/client.py` for mainnet.
- **Quantity precision** – the bot passes the quantity exactly as provided. If the testnet rejects an order due to precision rules (LOT_SIZE filter), adjust your quantity accordingly (e.g. `0.001` for BTCUSDT).
- **Hedge mode** – the bot assumes one-way (non-hedge) position mode. If your testnet account is in hedge mode, add `positionSide=LONG/SHORT` to the order params in `bot/orders.py`.
- **No position management** – this bot places orders only; it does not track open positions or PnL.

---

## Running Tests (optional)

```bash
pip install pytest
pytest tests/          # if a tests/ directory is present
```

---

## Dependencies

| Package  | Purpose                          |
|----------|----------------------------------|
| requests | HTTP client with retry support   |

No `python-binance` or other Binance SDK is used – all signing and requests are handled directly for transparency and minimal footprint.
