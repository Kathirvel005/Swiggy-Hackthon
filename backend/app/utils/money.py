"""Decimal arithmetic helpers for exact financial calculations."""

from decimal import Decimal, ROUND_HALF_UP
from typing import Union

MONEY_QUANT = Decimal("0.01")
ZERO = Decimal("0.00")


def to_decimal(value: Union[Decimal, int, float, str, None]) -> Decimal:
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def quantize_money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def money_to_paise(value: Decimal) -> int:
    return int((quantize_money(value) * 100).to_integral_value(rounding=ROUND_HALF_UP))


def paise_to_money(paise: int) -> Decimal:
    return (Decimal(paise) / Decimal(100)).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
