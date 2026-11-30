"""Entrada decimal inequívoca: coma o punto decimal, sin separadores de miles."""

import re
from decimal import Decimal

from core.models import ValidationError, validated_decimal


def parse_number(text: str, name: str) -> Decimal:
    text = text.strip()
    if not text:
        raise ValidationError({name: "Completa este campo."})
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)", text):
        raise ValidationError({name: "Usa números sin separadores de miles."})
    return validated_decimal(Decimal(text.replace(",", ".")), name)
