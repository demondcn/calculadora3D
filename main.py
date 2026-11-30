"""Inicio de Calculadora de Costos 3D: python main.py."""

import sys

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.styles import apply_theme


def main() -> int:
    app = QApplication(sys.argv)
    app.setOrganizationName("Calculadora3D")
    app.setApplicationName("CalculadoraCostos3D")
    app.setApplicationDisplayName("Calculadora de Costos 3D")
    QLocale.setDefault(QLocale(QLocale.Language.Spanish, QLocale.Country.Colombia))
    apply_theme(app)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
