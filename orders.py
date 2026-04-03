"""
Order placement logic.

Translates validated parameters into Binance API calls and returns
a structured OrderResult for the CLI layer to display.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from .client import BinanceFuturesClient
from .logging_config import get_logger
from .validators import validate_all

logger = get_logger("orders")


# ─────────────────────────────────────────────────────────────────────────────
# Result Model
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class OrderResult:
    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    orig_qty: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    price: Optional[str] = None
    time_in_force: Optional[str] = None
    raw_response: dict = field(default_factory=dict)
    error_message: Optional[str] = None

    def display(self) -> str:
        if not self.success:
            return f"✗ Order FAILED: {self.error_message}"

        lines = [
            "✓ Order placed successfully",
            f"  Order ID      : {self.order_id}",
            f"  Client OID    : {self.client_order_id}",
            f"  Symbol        : {self.symbol}",
            f"  Side          : {self.side}",
            f"  Type          : {self.order_type}",
            f"  Status        : {self.status}",
            f"  Orig Qty      : {self.orig_qty}",
            f"  Executed Qty  : {self.executed_qty}",
        ]

        if self.avg_price and float(self.avg_price or 0) > 0:
            lines.append(f"  Avg Price     : {self.avg_price}")

        if self.price and float(self.price or 0) > 0:
            lines.append(f"  Limit Price   : {self.price}")

        if self.time_in_force:
            lines.append(f"  Time-in-Force : {self.time_in_force}")

        return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Response Parser
# ─────────────────────────────────────────────────────────────────────────────

def _parse_response(response: dict) -> OrderResult:
    return OrderResult(
        success=True,
        order_id=response.get("orderId"),
        client_order_id=response.get("clientOrderId"),
        symbol=response.get("symbol"),
        side=response.get("side"),
        order_type=response.get("type"),
        status=response.get("status"),
        orig_qty=response.get("origQty"),
        executed_qty=response.get("executedQty"),
        avg_price=response.get("avgPrice"),
        price=response.get("price"),
        time_in_force=response.get("timeInForce"),
        raw_response=response,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Main Order Function
# ─────────────────────────────────────────────────────────────────────────────

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
    time_in_force: str = "GTC",
) -> OrderResult:

    # ── Validate inputs ───────────────────────────────────────────────────────
    try:
        params = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )
    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        return OrderResult(success=False, error_message=str(exc))

    clean_symbol = params["symbol"]
    clean_side = params["side"]
    clean_type = params["order_type"]
    clean_qty = params["quantity"]
    clean_price: Optional[Decimal] = params["price"]

    # ── Build order payload ───────────────────────────────────────────────────
    order_params = {
        "symbol": clean_symbol,
        "side": clean_side,
        "type": clean_type,
        "quantity": str(clean_qty),
    }

    # ✅ LIMIT ORDER
    if clean_type == "LIMIT":
        if not clean_price:
            return OrderResult(success=False, error_message="LIMIT requires price")

        order_params["price"] = str(clean_price)
        order_params["timeInForce"] = time_in_force

    # ✅ MARKET ORDER
    elif clean_type == "MARKET":
        pass

    else:
        return OrderResult(success=False, error_message=f"Unsupported order type: {clean_type}")

    # ── Logging request ───────────────────────────────────────────────────────
    logger.info(
        "Placing order | symbol=%s side=%s type=%s qty=%s price=%s",
        clean_symbol,
        clean_side,
        clean_type,
        clean_qty,
        clean_price,
    )

    # ── Execute order ─────────────────────────────────────────────────────────
    try:
        response = client.place_order(**order_params)
    except Exception as exc:
        logger.error("Order placement failed: %s", exc)
        return OrderResult(success=False, error_message=str(exc))

    # ── Logging response ──────────────────────────────────────────────────────
    logger.info(
        "Order accepted | orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )

    logger.debug("Full response: %s", json.dumps(response, indent=2))

    return _parse_response(response)