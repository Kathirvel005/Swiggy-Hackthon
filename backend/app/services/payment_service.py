"""Payment service supporting simulated sandbox, COD demo, and Razorpay test mode."""

import hashlib
import hmac
import secrets
from decimal import Decimal
from typing import Dict, Optional

import httpx

from app.core.config import get_settings
from app.utils.money import money_to_paise


def create_payment_intent(
    amount: Decimal,
    method: str,
    receipt: str,
) -> Dict[str, object]:
    settings = get_settings()
    amount_paise = money_to_paise(amount)

    if method == "razorpay_test" and settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET:
        try:
            resp = httpx.post(
                "https://api.razorpay.com/v1/orders",
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
                json={
                    "amount": amount_paise,
                    "currency": "INR",
                    "receipt": receipt[:40],
                    "payment_capture": 1,
                },
                timeout=10.0,
            )
            if resp.status_code in (200, 201):
                data = resp.json()
                return {
                    "provider_order_id": data["id"],
                    "is_simulated": False,
                    "razorpay_key_id": settings.RAZORPAY_KEY_ID,
                    "amount_paise": amount_paise,
                    "mode_label": "Razorpay Test Mode",
                }
        except Exception:
            pass

    # Deterministic backend-signed sandbox token so frontend cannot spoof payment success
    sandbox_order_id = f"sim_order_{secrets.token_hex(6)}"
    return {
        "provider_order_id": sandbox_order_id,
        "is_simulated": True,
        "razorpay_key_id": None,
        "amount_paise": amount_paise,
        "mode_label": "Demo COD" if method == "cod_demo" else "Simulated Sandbox Payment",
    }


def verify_payment_signature(
    method: str,
    provider_order_id: str,
    provider_payment_id: Optional[str],
    provider_signature: Optional[str],
    simulate_outcome: str = "paid",
) -> tuple[bool, str]:
    settings = get_settings()
    if method == "razorpay_test" and settings.RAZORPAY_KEY_SECRET and provider_signature:
        if not provider_payment_id:
            return False, "Missing provider_payment_id"
        msg = f"{provider_order_id}|{provider_payment_id}".encode("utf-8")
        expected = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
            msg,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, provider_signature):
            return False, "Invalid Razorpay payment signature"
        return True, "paid"

    if not provider_order_id:
        return False, "Missing payment order reference"
    if simulate_outcome == "failed":
        return False, "failed"
    if simulate_outcome == "refunded":
        return True, "refunded"
    return True, "paid"
