"""Presentación del desglose y texto copiable de un cálculo terminado."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from core.models import CostResult
from ui.styles import MUTED, TEAL, TEXT, label
from ui.widgets import Button, CostBar, Divider, MoneyCard, Panel
from utils.currency import format_cop, format_number


ROWS = (
    ("costo_material", "Precio material"),
    ("costo_luz", "Precio luz"),
    ("desgaste_maquina", "Desgaste máquina"),
    ("margen_error", "Margen de error"),
    ("insumos", "Insumos"),
)


def summary_text(result: CostResult, sale_type: str) -> str:
    lines = ["Calculadora de Costos 3D", "Moneda: COP", ""]
    lines.extend(f"{title}: {format_cop(getattr(result, key))}" for key, title in ROWS)
    lines.extend([
        "", f"Costo luz y material: {format_cop(result.costo_luz_material)}",
        f"Costo total: {format_cop(result.costo_total)}", "",
        f"Precio {sale_type}: {format_cop(result.total_cobrar)}",
        f"Precio Mercado Libre: {format_cop(result.precio_mercadolibre)}",
    ])
    return "\n".join(lines)


class SummaryPanel(Panel):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(6)
        heading = QHBoxLayout()
        heading.addWidget(label("Resumen de Costos", 19, TEXT, True))
        heading.addStretch()
        heading.addWidget(label("COP", 11, TEAL, True))
        layout.addLayout(heading)
        self.context = label("Completa los datos de tu pieza para empezar.", 12, MUTED)
        self.context.setWordWrap(True)
        layout.addWidget(self.context)
        layout.addSpacing(5)
        self.bar = CostBar()
        layout.addWidget(self.bar)
        layout.addSpacing(2)
        self.values = {}
        for index, (key, title) in enumerate(ROWS):
            row = QHBoxLayout()
            row.setContentsMargins(0, 4, 0, 4)
            row.addWidget(label("●", 9, self.bar.COLORS[index]))
            row.addWidget(label(title, 13, MUTED))
            row.addStretch()
            value = label("—", 14, TEXT, True)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            row.addWidget(value)
            self.values[key] = value
            layout.addLayout(row)
        layout.addWidget(Divider())
        for key, title in (("costo_luz_material", "Costo luz y material"), ("costo_total", "Costo total")):
            row = QHBoxLayout()
            row.setContentsMargins(0, 4, 0, 4)
            row.addWidget(label(title, 13, TEXT if key == "costo_total" else MUTED, key == "costo_total"))
            row.addStretch()
            value = label("—", 15, TEXT, True)
            row.addWidget(value)
            self.values[key] = value
            layout.addLayout(row)
        self.total = MoneyCard("TOTAL A COBRAR", "Costo total × multiplicador de ganancia")
        self.marketplace = MoneyCard("PRECIO MERCADO LIBRE", "Total a cobrar + recargo configurado", True)
        layout.addWidget(self.total)
        layout.addWidget(self.marketplace)
        self.values["total_cobrar"] = self.total.value
        self.values["precio_mercadolibre"] = self.marketplace.value
        layout.addStretch(1)
        self.copy_button = Button("Copiar Resumen")
        self.copy_button.setEnabled(False)
        layout.addWidget(self.copy_button)
        note = label("El recargo se aplica sobre el total a cobrar.", 11, MUTED)
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(note)

    def clear(self, edited: bool = False):
        for key, value in self.values.items():
            value.setText("$ —" if key in ("total_cobrar", "precio_mercadolibre") else "—")
        self.context.setText("Hay cambios. Presiona CALCULAR para actualizar." if edited else "Completa los datos de tu pieza para empezar.")
        self.bar.values = []
        self.bar.update()
        self.copy_button.setEnabled(False)
        self.copy_button.setText("Copiar Resumen")
        self.total.subtitle.setText("Costo total × multiplicador de ganancia")
        self.marketplace.subtitle.setText("Total a cobrar + recargo configurado")

    def display(self, result: CostResult, piece, sale_type, multiplier, surcharge):
        for key, value in self.values.items():
            value.setText(format_cop(getattr(result, key)))
        self.context.setText(f"{piece.horas} h {piece.minutos:02d} min  ·  {format_number(piece.gramos_filamento)} g  ·  {sale_type}")
        self.total.subtitle.setText(f"{sale_type} · costo total × {format_number(multiplier)}")
        self.marketplace.subtitle.setText(f"Incluye {format_number(surcharge)} % de recargo sobre el total")
        self.total.fit_value()
        self.marketplace.fit_value()
        self.bar.values = [getattr(result, key) for key, _ in ROWS]
        self.bar.update()
        self.copy_button.setEnabled(True)
