"""Capturas reproducibles con datos de prueba; no modifica la configuración real."""

import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication

from tests.examples import EXPECTED, FIXED, PIECE
from ui.main_window import MainWindow
from ui.styles import apply_theme
from ui.widgets import app_icon
from utils.settings import SettingsStore


def main():
    app = QApplication([])
    apply_theme(app)
    output = Path(__file__).resolve().parents[1] / "docs"
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        window = MainWindow(SettingsStore(Path(temporary) / "config.json"))
        window.show()
        app.processEvents()
        window.grab().save(str(output / "inicio.png"))
        for key, value in {**asdict(FIXED), **asdict(PIECE)}.items():
            window.fields[key].setText(str(value))
        window.calculate()
        app.processEvents()
        for key, expected in EXPECTED.items():
            actual = window.summary.values[key].text()
            assert actual == expected, (key, actual, expected)
            print(f"{key}: {actual}")
        window.grab().save(str(output / "calculadora.png"))
        print(f"Window: {window.width()} x {window.height()}")
        print(f"Scroll input: {window.input_scroll.verticalScrollBar().maximum()}")
        print(f"Scroll summary: {window.summary_scroll.verticalScrollBar().maximum()}")
        assert window.input_scroll.verticalScrollBar().maximum() == 0
        assert window.summary_scroll.verticalScrollBar().maximum() == 0
        window.sale_type.setCurrentText("Personalizado")
        window.fields["multiplicador"].setText("2,5")
        window.calculate()
        app.processEvents()
        window.grab().save(str(output / "personalizado.png"))
        window.fields["minutos"].setText("60")
        window.fields["horas_desgaste"].setText("0")
        window.calculate()
        app.processEvents()
        window.grab().save(str(output / "validacion.png"))
        window.resize(940, 600)
        app.processEvents()
        window.grab().save(str(output / "compacta.png"))
        window.close()
        app.processEvents()
        assets = output.parent / "assets"
        assets.mkdir(exist_ok=True)
        assert app_icon().pixmap(256, 256).save(str(assets / "app.ico"))
    print(f"Capturas guardadas en {output}")


if __name__ == "__main__":
    main()
