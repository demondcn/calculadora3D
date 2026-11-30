"""Formato COP con redondeo comercial solo al presentar el resultado."""

from decimal import Decimal
from fractions import Fraction


def format_cop(value: Fraction | Decimal | int) -> str:
    amount = Fraction(value)
    negative = amount < 0
    cents = abs(amount) * 100
    # ROUND_HALF_UP exacto, independiente del contexto global de Decimal.
    rounded = (2 * cents.numerator + cents.denominator) // (2 * cents.denominator)
    whole, decimal = divmod(rounded, 100)
    integer_text = f"{whole:,}".replace(",", ".")
    suffix = f",{decimal:02d}" if decimal else ""
    sign = "-" if negative and rounded else ""
    return f"$ {sign}{integer_text}{suffix}"


def format_number(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")
