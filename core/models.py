"""Entradas decimales y resultados racionales exactos."""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from fractions import Fraction


PRESET_MULTIPLIERS = {
    "Minorista": Decimal("4"),
    "Mayorista": Decimal("3"),
    "Llaveros": Decimal("5"),
}


@dataclass(frozen=True)
class FixedCosts:
    precio_kg_filamento: Decimal = Decimal("80000")
    precio_kwh: Decimal = Decimal("863.61")
    consumo_w: Decimal = Decimal("120")
    horas_desgaste: Decimal = Decimal("2880")
    precio_repuestos: Decimal = Decimal("60000")
    porcentaje_margen_error: Decimal = Decimal("8")
    porcentaje_mercadolibre: Decimal = Decimal("20")


@dataclass(frozen=True)
class Piece:
    horas: int = 0
    minutos: int = 0
    gramos_filamento: Decimal = Decimal("0")
    insumos: Decimal = Decimal("0")


@dataclass(frozen=True)
class CostResult:
    tiempo_horas: Fraction
    costo_material: Fraction
    costo_luz: Fraction
    desgaste_maquina: Fraction
    margen_error: Fraction
    insumos: Fraction
    costo_luz_material: Fraction
    costo_total: Fraction
    total_cobrar: Fraction
    precio_mercadolibre: Fraction


@dataclass(frozen=True)
class AppSettings:
    fixed: FixedCosts = field(default_factory=FixedCosts)
    multipliers: dict[str, Decimal] = field(
        default_factory=lambda: {**PRESET_MULTIPLIERS, "Personalizado": Decimal("4")}
    )


class ValidationError(ValueError):
    """Errores por nombre de campo, utilizables también fuera de la UI."""

    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__("; ".join(f"{key}: {value}" for key, value in errors.items()))


def validated_decimal(value: object, name: str) -> Decimal:
    """Valida números finitos sin convertir primero a float."""
    try:
        if isinstance(value, bool):
            raise ValueError
        number = Decimal(str(value))
        if not number.is_finite():
            raise ValueError
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError({name: "Escribe un número válido."}) from None
    if number < 0:
        raise ValidationError({name: "El valor no puede ser negativo."})
    if name in ("horas_desgaste", "multiplicador") and number <= 0:
        raise ValidationError({name: "El valor debe ser mayor que cero."})
    if name in ("horas", "minutos") and number != number.to_integral_value():
        raise ValidationError({name: "Escribe un número entero."})
    if name == "minutos" and number > 59:
        raise ValidationError({name: "Usa un valor entre 0 y 59."})
    return number
