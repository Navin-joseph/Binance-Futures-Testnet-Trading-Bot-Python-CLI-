
#!/usr/bin/env python3
"""
cli.py – Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

# Stop-Market SELL
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 50000

# Load credentials from env vars (recommended)
export BINANCE_API_KEY=your_key
export BINANCE_API_SECRET=your_secret
python cli.py --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
"""

from __future__ import annotations

import argparse
import os
from dotenv import load_dotenv
load_dotenv()
import sys
import textwrap


from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order


# ── Logging setup (must happen before any logger usage) ───────────────────────
setup_logging("DEBUG")  # Console shows WARNING+; file captures DEBUG+
logger = get_logger("cli")


# ─────────────────────────────────────────────────────────────────────────────
# Argument parser
# ─────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.dedent(
            """\
            ┌─────────────────────────────────────────┐
            │  Binance Futures Testnet  –  Trading Bot │
            └─────────────────────────────────────────┘
            Place MARKET, LIMIT, or STOP_MARKET orders on the
            Binance USDT-M Futures Testnet.

            Credentials are read from environment variables:
              BINANCE_API_KEY
              BINANCE_API_SECRET

            Or pass them explicitly via --api-key / --api-secret.
            """
        ),
        epilog=textwrap.dedent(
            """\
            Examples:
              python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
              python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000
              python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 50000
            """
        ),
    )

    # ── Credentials ────────────────────────────────────────────────────────
    creds = parser.add_argument_group("credentials (override env vars)")
    creds.add_argument(
        "--api-key",
        metavar="KEY",
        default=None,
        help="BINANCE_API_KEY (BINANCE_API_KEY)",
    )
    creds.add_argument(
        "--api-secret",
        metavar="SECRET",
        default=None,
        help="BINANCE_API_SECRET (BINANCE_API_SECRET)",
    )

    # ── Order parameters ───────────────────────────────────────────────────
    order = parser.add_argument_group("order parameters")
    order.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        metavar="SIDE",
        help="BUY or SELL",
    )
    order.add_argument(
        "--type", "-t",
        required=True,
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        metavar="TYPE",
        help="MARKET | LIMIT | STOP_MARKET",
    )
    order.add_argument(
        "--quantity", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity (base asset)",
    )
    order.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders)",
    )
    order.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    order.add_argument(
        "--time-in-force",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        metavar="TIF",
        help="Time-in-force for LIMIT orders: GTC (default) | IOC | FOK",
    )

    # ── Misc ───────────────────────────────────────────────────────────────
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: WARNING)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs and print the order summary without submitting",
    )

    return parser


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    api_key = args.api_key or os.environ.get("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.environ.get("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        print(
            "\nERROR: API credentials not found.\n"
            "Set environment variables BINANCE_API_KEY and BINANCE_API_SECRET,\n"
            "or pass --api-key / --api-secret flags.\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def _print_request_summary(args: argparse.Namespace) -> None:
    print("\n" + "─" * 44)
    print("  ORDER REQUEST SUMMARY")
    print("─" * 44)
    print(f"  Symbol        : {args.symbol.upper()}")
    print(f"  Side          : {args.side.upper()}")
    print(f"  Type          : {args.order_type.upper()}")
    print(f"  Quantity      : {args.quantity}")
    if args.price:
        print(f"  Limit Price   : {args.price}")
    if args.stop_price:
        print(f"  Stop Price    : {args.stop_price}")
    if args.order_type.upper() == "LIMIT":
        print(f"  Time-in-Force : {args.time_in_force}")
    print("─" * 44)


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Reconfigure console log level if user passed --log-level
    setup_logging(args.log_level)

    _print_request_summary(args)

    if args.dry_run:
        print("\n[DRY RUN] Skipping order submission.\n")
        return

    api_key, api_secret = _resolve_credentials(args)

    # Initialise client
    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        print(f"\nERROR: {exc}\n", file=sys.stderr)
        sys.exit(1)

    # Place order
    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
        time_in_force=args.time_in_force,
    )

    print("\n" + "─" * 44)
    print("  ORDER RESPONSE")
    print("─" * 44)
    print(result.display())
    print("─" * 44 + "\n")

    if not result.success:
        sys.exit(1)


if __name__ == "__main__":
    main()
