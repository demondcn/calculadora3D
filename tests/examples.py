from decimal import Decimal as D

from core.models import FixedCosts, Piece


FIXED = FixedCosts(D("15000"), D("140"), D("120"), D("2880"), D("150000"), D("8"), D("20"))
PIECE = Piece(19, 20, D("465"), D("0"))
EXPECTED = {
    "costo_material": "$ 6.975",
    "costo_luz": "$ 324,80",
    "desgaste_maquina": "$ 1.006,94",
    "margen_error": "$ 583,98",
    "insumos": "$ 0",
    "costo_luz_material": "$ 7.299,80",
    "costo_total": "$ 8.890,73",
    "total_cobrar": "$ 35.562,91",
    "precio_mercadolibre": "$ 42.675,50",
}
