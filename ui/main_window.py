"""Composición de la ventana y coordinación de las acciones del usuario."""

from dataclasses import asdict
from decimal import Decimal

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from core.calculator import calculate_costs
from core.models import AppSettings, FixedCosts, Piece, ValidationError
from ui.styles import ERROR, MUTED, TEAL, TEXT, label, text_color
from ui.summary import SummaryPanel, summary_text
from ui.widgets import Button, Field, Panel, SaleCombo, app_icon
from utils.currency import format_number
from utils.settings import SettingsStore


FIXED_FIELDS = (
    ("precio_kg_filamento", "Precio KG filamento · COP"),
    ("precio_kwh", "Precio kWh · COP"),
    ("consumo_w", "Consumo real de la impresora · W"),
    ("horas_desgaste", "Horas de desgaste / vida útil"),
    ("precio_repuestos", "Repuestos / mantenimiento · COP"),
    ("porcentaje_margen_error", "Margen de error · %"),
    ("porcentaje_mercadolibre", "Recargo Mercado Libre · %"),
)


class MainWindow(QMainWindow):
    def __init__(self, store: SettingsStore | None = None):
        super().__init__()
        self.store = store or SettingsStore()
        self.settings, load_warning = self.store.load()
        self.fields = {}
        self.last_result = None
        self.last_sale_type = ""
        self.setWindowTitle("Calculadora de Costos 3D")
        self.setWindowIcon(app_icon())
        self.resize(1100, 750)
        self.setMinimumSize(940, 600)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(500)
        self.save_timer.timeout.connect(self.save_settings)
        self.copy_timer = QTimer(self)
        self.copy_timer.setSingleShot(True)
        self.copy_timer.timeout.connect(lambda: self.summary.copy_button.setText("Copiar Resumen"))
        self._build_ui()
        for field in self.fields.values():
            field.textChanged.connect(self._input_changed)
        self.sale_type.currentTextChanged.connect(self._sale_changed)
        self.calculate_button.clicked.connect(self.calculate)
        self.clear_button.clicked.connect(self.clear_piece)
        self.summary.copy_button.clicked.connect(self.copy_summary)
        self.shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        self.shortcut.activated.connect(self.calculate)
        self._sale_changed()
        self.save_timer.stop()
        self.footer.setToolTip(f"Configuración: {self.store.path}")
        if load_warning:
            self._set_status(load_warning, error=True)
        else:
            self.save_settings()

    @staticmethod
    def _scroll(widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(widget)
        scroll.setMinimumWidth(0)
        return scroll

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 18, 24, 12)
        root.setSpacing(12)
        header = QHBoxLayout()
        header.setSpacing(13)
        logo = QLabel()
        logo.setPixmap(app_icon().pixmap(46, 46))
        header.addWidget(logo)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(label("Calculadora de Costos 3D", 24, TEXT, True))
        titles.addWidget(label("De tu impresión al precio de venta.", 12, MUTED))
        header.addLayout(titles)
        header.addStretch()
        header.addWidget(label("●  Sin conexión   /   COP", 11, TEAL))
        root.addLayout(header)
        root.addSpacing(2)

        body = QHBoxLayout()
        body.setSpacing(18)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(9)
        inputs = QWidget()
        cards = QVBoxLayout(inputs)
        cards.setContentsMargins(0, 0, 5, 0)
        cards.setSpacing(9)
        cards.addWidget(self._fixed_card())
        cards.addWidget(self._piece_card())
        cards.addWidget(self._profit_card())
        cards.addStretch(1)
        self.input_scroll = self._scroll(inputs)
        left_layout.addWidget(self.input_scroll, 1)
        self.error_message = label("", 11, ERROR)
        self.error_message.setWordWrap(True)
        self.error_message.hide()
        left_layout.addWidget(self.error_message)
        self.calculate_button = Button("CALCULAR   →", primary=True)
        self.calculate_button.setAccessibleName("CALCULAR")
        self.calculate_button.setToolTip("Calcular el precio de venta (Ctrl + Enter)")
        left_layout.addWidget(self.calculate_button)
        body.addWidget(left, 55)
        self.summary = SummaryPanel()
        self.summary_scroll = self._scroll(self.summary)
        body.addWidget(self.summary_scroll, 45)
        root.addLayout(body, 1)
        footer_row = QHBoxLayout()
        self.footer = label("Gastos fijos guardados automáticamente", 10, MUTED)
        self.footer.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        footer_row.addWidget(self.footer, 1)
        footer_row.addWidget(label("PRECISIÓN EN CADA PIEZA", 9, MUTED))
        root.addLayout(footer_row)

    def _card(self, number: str, title: str):
        card = Panel()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 11, 14, 11)
        layout.setSpacing(7)
        heading = QHBoxLayout()
        heading.setSpacing(8)
        heading.addWidget(label(number, 10, TEAL, True))
        heading.addWidget(label(title, 15, TEXT, True))
        heading.addStretch()
        layout.addLayout(heading)
        return card, layout, heading

    def _field(self, key: str, title: str, value: str, placeholder: str = "0") -> Field:
        field = Field(title, key, value, placeholder)
        self.fields[key] = field.edit
        return field

    def _fixed_card(self):
        card, layout, _ = self._card("01", "Gastos Fijos")
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(5)
        for index, (key, title) in enumerate(FIXED_FIELDS):
            value = format_number(getattr(self.settings.fixed, key))
            field = self._field(key, title, value)
            if key == "horas_desgaste":
                hint = label("Cantidad estimada de horas entre mantenimientos o reposición de componentes.", 10, MUTED)
                hint.setWordWrap(True)
                field.layout().addWidget(hint)
            grid.addWidget(field, index // 2, index % 2, Qt.AlignmentFlag.AlignTop)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)
        return card

    def _piece_card(self):
        card, layout, heading = self._card("02", "Pieza")
        self.clear_button = Button("Limpiar Pieza", compact=True)
        self.clear_button.setFixedWidth(108)
        self.clear_button.setFixedHeight(26)
        heading.addWidget(self.clear_button)
        row = QHBoxLayout()
        row.setSpacing(8)
        for key, title, value, placeholder, stretch in (
            ("horas", "Horas", "0", "19", 2),
            ("minutos", "Minutos", "0", "20", 2),
            ("gramos_filamento", "Filamento · g", "", "Ej. 465", 3),
            ("insumos", "Insumos · COP", "0", "0", 3),
        ):
            row.addWidget(self._field(key, title, value, placeholder), stretch)
        layout.addLayout(row)
        hint = label("Insumos: pintura, imanes, tornillos, empaques y otros accesorios.", 10, MUTED)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        return card

    def _profit_card(self):
        card, layout, _ = self._card("03", "Ganancia")
        row = QHBoxLayout()
        row.setSpacing(12)
        selector = QVBoxLayout()
        selector.setSpacing(3)
        caption = label("Tipo de venta", 11, MUTED)
        self.sale_type = SaleCombo()
        caption.setBuddy(self.sale_type)
        selector.addWidget(caption)
        selector.addWidget(self.sale_type)
        row.addLayout(selector, 3)
        self.custom_field = self._field("multiplicador", "Multiplicador", format_number(self.settings.multipliers["Personalizado"]))
        row.addWidget(self.custom_field, 2)
        self.multiplier_display = label("×4", 24, TEAL, True)
        self.multiplier_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self.multiplier_display, 2)
        layout.addLayout(row)
        reference = "    ·    ".join(f"{name} → ×{format_number(self.settings.multipliers[name])}" for name in ("Minorista", "Mayorista", "Llaveros"))
        layout.addWidget(label(reference, 10, MUTED))
        return card

    def _set_status(self, text: str, error: bool = False):
        self.footer.setText(text)
        text_color(self.footer, ERROR if error else MUTED)
        self.footer.setToolTip(f"{text}\nConfiguración: {self.store.path}")

    def _input_changed(self):
        if self.last_result is not None:
            self.last_result = None
            self.summary.clear(edited=True)
        self.error_message.hide()
        self.save_timer.start()

    def _sale_changed(self):
        custom = self.sale_type.currentText() == "Personalizado"
        self.custom_field.setVisible(custom)
        self.multiplier_display.setVisible(not custom)
        if not custom:
            value = self.settings.multipliers[self.sale_type.currentText()]
            self.multiplier_display.setText(f"×{format_number(value)}")
        self._input_changed()

    def save_settings(self):
        # Una pieza incompleta no debe impedir guardar los gastos fijos válidos.
        costs = asdict(self.settings.fixed)
        for key, _ in FIXED_FIELDS:
            try:
                costs[key] = self.fields[key].value()
            except ValidationError:
                pass  # Conservar el último valor válido de este campo.
        multipliers = self.settings.multipliers.copy()
        try:
            multipliers["Personalizado"] = self.fields["multiplicador"].value()
        except ValidationError:
            pass
        settings = AppSettings(FixedCosts(**costs), multipliers)
        try:
            self.store.save(settings)
        except OSError:
            self._set_status("No se pudo guardar la configuración. Revisa los permisos de la carpeta.", error=True)
        else:
            self.settings = settings
            self._set_status("Gastos fijos guardados automáticamente")

    def calculate(self):
        self.save_timer.stop()
        values, errors = {}, {}
        custom = self.sale_type.currentText() == "Personalizado"
        for key, edit in self.fields.items():
            if key == "multiplicador" and not custom:
                edit.set_error("")
                continue
            try:
                values[key] = edit.value()
                edit.set_error("")
            except ValidationError as exc:
                errors.update(exc.errors)
                edit.set_error(exc.errors[key])
        if errors:
            self.save_settings()
            self.last_result = None
            self.summary.clear()
            first = next(iter(errors))
            self.error_message.setText(f"Revisa los campos marcados. {errors[first]}")
            self.error_message.show()
            self.input_scroll.ensureWidgetVisible(self.fields[first])
            self.fields[first].setFocus()
            return
        fixed = FixedCosts(**{key: values[key] for key, _ in FIXED_FIELDS})
        piece = Piece(int(values["horas"]), int(values["minutos"]), values["gramos_filamento"], values["insumos"])
        sale_type = self.sale_type.currentText()
        multiplier = values["multiplicador"] if custom else self.settings.multipliers[sale_type]
        result = calculate_costs(fixed, piece, multiplier)
        self.last_result, self.last_sale_type = result, sale_type
        self.error_message.hide()
        self.summary.display(result, piece, sale_type, multiplier, fixed.porcentaje_mercadolibre)
        self.save_settings()

    def clear_piece(self):
        for key in ("horas", "minutos", "gramos_filamento", "insumos"):
            self.fields[key].setText("" if key == "gramos_filamento" else "0")
            self.fields[key].set_error("")
        self.last_result = None
        self.summary.clear()
        self.error_message.hide()
        self.fields["horas"].setFocus()

    def copy_summary(self):
        if self.last_result is not None:
            QApplication.clipboard().setText(summary_text(self.last_result, self.last_sale_type))
            self.summary.copy_button.setText("Resumen copiado ✓")
            self.copy_timer.start(1800)

    def closeEvent(self, event):
        self.save_timer.stop()
        self.copy_timer.stop()
        self.save_settings()
        super().closeEvent(event)
