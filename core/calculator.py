"""Fórmulas solicitadas. Sin Qt, flotantes ni redondeos intermedios."""

from dataclasses import asdict
from fractions import Fraction

from core.models import CostResult, FixedCosts, Piece, ValidationError, validated_decimal


def calculate_costs(fixed: FixedCosts, piece: Piece, multiplier: object) -> CostResult:
    inputs = {**asdict(fixed), **asdict(piece), "multiplicador": multiplier}
    values: dict[str, Fraction] = {}
    errors: dict[str, str] = {}
    for name, value in inputs.items():
        try:
            values[name] = Fraction(validated_decimal(value, name))
        except ValidationError as exc:
            errors.update(exc.errors)
    if errors:
        raise ValidationError(errors)

    # Fraction conserva incluso minutos / 60 y divisiones periódicas exactamente.
    v = values
    tiempo = v["horas"] + v["minutos"] / 60
    material = v["precio_kg_filamento"] / 1000 * v["gramos_filamento"]
    luz = tiempo * (v["consumo_w"] / 1000) * v["precio_kwh"]
    desgaste = (v["precio_repuestos"] / v["horas_desgaste"]) * tiempo
    luz_material = material + luz
    margen = luz_material * (v["porcentaje_margen_error"] / 100)
    costo_total = material + luz + desgaste + margen + v["insumos"]
    total_cobrar = costo_total * v["multiplicador"]
    precio_ml = total_cobrar * (1 + v["porcentaje_mercadolibre"] / 100)
    return CostResult(
        tiempo, material, luz, desgaste, margen, v["insumos"],
        luz_material, costo_total, total_cobrar, precio_ml,
    )
