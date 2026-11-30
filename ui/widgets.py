"""Componentes pintados con QPainter sobre controles nativos accesibles."""

from decimal import Decimal

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from core.models import ValidationError
from ui.styles import BG, CARD, ERROR, GOLD, INPUT, LINE, MUTED, TEAL, TEXT, font, label
from utils.numbers import parse_number


class Panel(QFrame):
    def __init__(self, background: str = CARD, border: str = LINE, radius: int = 12):
        super().__init__()
        self.background, self.border, self.radius = background, border, radius

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(self.border), 1))
        painter.setBrush(QColor(self.background))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), self.radius, self.radius)


class Button(QPushButton):
    def __init__(self, text: str, primary: bool = False, compact: bool = False):
        super().__init__(text)
        self.primary = primary
        self.compact = compact
        self.setFont(font(13 if compact else 14, primary))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(28 if compact else 44)
        self.setMouseTracking(True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.primary:
            background = "#91ecd5" if self.underMouse() else TEAL
            if self.isDown():
                background = "#55bea5"
            foreground = BG
        else:
            background = "#273344" if self.underMouse() else CARD
            foreground = TEXT if self.isEnabled() else "#68778c"
        painter.setBrush(QColor(background))
        painter.setPen(QPen(QColor(TEAL if self.hasFocus() else LINE), 1))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 8, 8)
        painter.setPen(QColor(foreground))
        painter.setFont(self.font())
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)


class NumberEdit(QLineEdit):
    def __init__(self, name: str, text: str, placeholder: str):
        super().__init__(text)
        self.name = name
        self.error = ""
        self.setObjectName(name)
        self.setAccessibleName(name)
        self.setFrame(False)
        self.setAutoFillBackground(False)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor(0, 0, 0, 0))
        self.setPalette(palette)
        self.setTextMargins(10, 1, 10, 1)
        self.setFixedHeight(32)
        self.setMinimumWidth(40)
        self.setMaxLength(32)
        self.setPlaceholderText(placeholder)
        self.setFont(font(13))
        self.setToolTip("Sin separadores de miles. Puedes usar coma o punto decimal.")
        self.textChanged.connect(self._edited)

    def _edited(self):
        if self.error:
            self.set_error("")

    def set_error(self, error: str):
        self.error = error
        self.setAccessibleDescription(error)
        self.setToolTip(error or "Sin separadores de miles. Puedes usar coma o punto decimal.")
        self.update()

    def value(self) -> Decimal:
        return parse_number(self.text(), self.name)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = ERROR if self.error else (TEAL if self.hasFocus() else LINE)
        painter.setPen(QPen(QColor(color), 1.5 if self.hasFocus() or self.error else 1))
        painter.setBrush(QColor(INPUT))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 6, 6)
        painter.end()
        super().paintEvent(event)
        # Dibujar el contorno después del estilo nativo: siempre visible,
        # incluso cuando Qt repinta el fondo del editor durante el enfoque.
        outline = QPainter(self)
        outline.setRenderHint(QPainter.RenderHint.Antialiasing)
        outline.setBrush(Qt.BrushStyle.NoBrush)
        outline.setPen(QPen(QColor(color), 1.5 if self.hasFocus() or self.error else 1))
        outline.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 6, 6)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        try:
            self.value()
            self.set_error("")
        except ValidationError as exc:
            self.set_error(exc.errors[self.name])
        self.update()


class Field(QWidget):
    def __init__(self, title: str, name: str, value: str, placeholder: str = "0"):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        self.caption = label(title, 11, MUTED)
        self.edit = NumberEdit(name, value, placeholder)
        self.caption.setBuddy(self.edit)
        self.edit.setAccessibleName(title)
        layout.addWidget(self.caption)
        layout.addWidget(self.edit)


class SaleCombo(QComboBox):
    def __init__(self):
        super().__init__()
        self.addItems(["Minorista", "Mayorista", "Llaveros", "Personalizado"])
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Tipo de venta")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(INPUT))
        painter.setPen(QPen(QColor(TEAL if self.hasFocus() else LINE), 1))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 6, 6)
        painter.setPen(QColor(TEXT))
        painter.drawText(self.rect().adjusted(11, 0, -28, 0), Qt.AlignmentFlag.AlignVCenter, self.currentText())
        x, y = self.width() - 17, self.height() / 2
        painter.setPen(QPen(QColor(MUTED), 1.6))
        painter.drawPolyline(QPolygonF([QPointF(x - 4, y - 2), QPointF(x, y + 2), QPointF(x + 4, y - 2)]))


class Divider(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(1)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(LINE))


class CostBar(QWidget):
    COLORS = [TEAL, "#90b6f9", "#b49df4", GOLD, "#b3becf"]

    def __init__(self):
        super().__init__()
        self.setFixedHeight(6)
        self.values = []

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        total = sum(self.values)
        if total <= 0:
            painter.fillRect(self.rect(), QColor(LINE))
            return
        start = 0
        for value, color in zip(self.values, self.COLORS):
            width = float(value / total) * self.width()
            painter.fillRect(QRectF(start, 0, width, self.height()), QColor(color))
            start += width


class MoneyCard(Panel):
    def __init__(self, title: str, subtitle: str, marketplace: bool = False):
        super().__init__("#302a1d" if marketplace else "#152d2c", "#655334" if marketplace else "#2c524d")
        color = GOLD if marketplace else TEAL
        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 11, 17, 12)
        layout.setSpacing(3)
        layout.addWidget(label(title, 11, color, True))
        self.value = label("$ —", 32 if marketplace else 27, color, True)
        self.value.setMinimumWidth(0)
        self.value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.value)
        self.subtitle = label(subtitle, 11, MUTED)
        layout.addWidget(self.subtitle)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_value()

    def fit_value(self):
        max_size = 32 if self.background == "#302a1d" else 27
        available = max(50, self.width() - 34)
        from PySide6.QtGui import QFontMetrics
        for size in range(max_size, 10, -1):
            chosen = font(size, True)
            if QFontMetrics(chosen).horizontalAdvance(self.value.text()) <= available:
                break
        self.value.setFont(chosen)


def app_icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#1e3c39"))
    painter.drawRoundedRect(QRectF(0, 0, 64, 64), 15, 15)
    painter.setPen(QPen(QColor(TEAL), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPolygon(QPolygonF([QPointF(32, 12), QPointF(50, 22), QPointF(50, 42), QPointF(32, 53), QPointF(14, 42), QPointF(14, 22)]))
    painter.drawPolyline(QPolygonF([QPointF(14, 22), QPointF(32, 33), QPointF(50, 22)]))
    painter.drawLine(QPointF(32, 33), QPointF(32, 53))
    painter.drawPolyline(QPolygonF([QPointF(23, 17), QPointF(41, 28), QPointF(41, 35)]))
    painter.end()
    return QIcon(pixmap)
