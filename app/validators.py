"""Checkout-flow validators: the app the Jenkins pipeline builds and tests.

Deliberately not a toy "add(a, b)" example — email format checking, card
number checksums, and order-total math with input validation are the kind
of logic that actually sits in front of a checkout flow.
"""

from __future__ import annotations

import re

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_email(email: str) -> bool:
    """Format-only check (no MX/DNS lookup) — good enough to reject junk input."""
    if not isinstance(email, str):
        return False
    return bool(_EMAIL_RE.match(email))


def luhn_checksum(card_number: str) -> bool:
    """Luhn algorithm: catches typos/transposed digits in a card number.

    This is NOT fraud detection or real payment validation — it's the same
    checksum used by every card issuer to reject a malformed number before
    it's ever sent to a payment processor.
    """
    digits = card_number.replace(" ", "").replace("-", "")
    if not digits.isdigit() or len(digits) < 12:
        return False

    total = 0
    reversed_digits = digits[::-1]
    for i, ch in enumerate(reversed_digits):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


class InvalidOrderError(ValueError):
    pass


def calculate_order_total(items: list[dict], coupon: str | None = None) -> float:
    """Sums `price * quantity` per item, then applies an optional coupon.

    Rejects negative quantity outright — this is the exact bug class found
    in juice-shop-checkout-security (POST /api/BasketItems accepting
    quantity: -5 with no validation, and checkout honoring the resulting
    negative total). The fix there is the same idea as the guard here:
    validate at the boundary instead of trusting whatever the client sends.
    """
    if not items:
        raise InvalidOrderError("Order must contain at least one item.")

    subtotal = 0.0
    for item in items:
        price = item.get("price")
        quantity = item.get("quantity")
        if not isinstance(price, (int, float)) or price < 0:
            raise InvalidOrderError(f"Invalid price: {price!r}")
        if not isinstance(quantity, int) or quantity <= 0:
            raise InvalidOrderError(f"Invalid quantity: {quantity!r} (must be a positive integer)")
        subtotal += price * quantity

    if coupon == "SAVE10":
        subtotal *= 0.9

    return round(subtotal, 2)
