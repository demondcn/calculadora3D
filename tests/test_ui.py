import tempfile
import unittest
from dataclasses import asdict
from decimal import Decimal as D
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from tests.examples import EXPECTED, FIXED, PIECE
from ui.main_window import MainWindow
from ui.styles import apply_theme
from utils.settings import SettingsStore


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = SettingsStore(Path(self.temp.name) / "config.json")
        self.window = MainWindow(self.store)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.temp.cleanup()

    def fill_example(self):
        for key, value in {**asdict(FIXED), **asdict(PIECE)}.items():
            self.window.fields[key].setText(str(value))

    def click_calculate(self):
        QTest.mouseClick(self.window.calculate_button, Qt.MouseButton.LeftButton)
        self.app.processEvents()

    def test_calculate_button_displays_all_expected_values(self):
        self.fill_example()
        self.click_calculate()
        for key, expected in EXPECTED.items():
            with self.subTest(key=key):
                self.assertEqual(self.window.summary.values[key].text(), expected)

    def test_invalid_fields_marked_without_closing(self):
        self.fill_example()
        for key, value in (("gramos_filamento", "-1"), ("minutos", "60"), ("horas_desgaste", "0"), ("precio_kwh", "")):
            self.window.fields[key].setText(value)
        self.click_calculate()
        self.assertIsNone(self.window.last_result)
        self.assertTrue(self.window.isVisible())
        self.assertTrue(self.window.error_message.isVisible())
        for key in ("gramos_filamento", "minutos", "horas_desgaste", "precio_kwh"):
            self.assertTrue(self.window.fields[key].error)

    def test_custom_multiplier_and_invalid_zero(self):
        self.fill_example()
        self.window.sale_type.setCurrentText("Personalizado")
        self.assertTrue(self.window.custom_field.isVisible())
        self.window.fields["multiplicador"].setText("2,5")
        self.click_calculate()
        self.assertEqual(self.window.last_result.total_cobrar, self.window.last_result.costo_total * Fraction(5, 2))
        self.window.fields["multiplicador"].setText("0")
        self.click_calculate()
        self.assertTrue(self.window.fields["multiplicador"].error)

    def test_copy_contains_calculated_sale_type_and_prices(self):
        self.fill_example()
        self.click_calculate()
        QTest.mouseClick(self.window.summary.copy_button, Qt.MouseButton.LeftButton)
        text = QApplication.clipboard().text()
        self.assertIn("Precio Minorista: $ 35.562,91", text)
        self.assertIn("Precio Mercado Libre: $ 42.675,50", text)
        self.assertIn("Costo luz y material: $ 7.299,80", text)

    def test_edit_invalidates_previous_result_and_copy(self):
        self.fill_example()
        self.click_calculate()
        self.window.fields["horas"].setText("20")
        self.assertIsNone(self.window.last_result)
        self.assertFalse(self.window.summary.copy_button.isEnabled())
        self.assertEqual(self.window.summary.total.value.text(), "$ —")

    def test_clear_preserves_fixed_costs_and_profit(self):
        self.fill_example()
        self.window.sale_type.setCurrentText("Mayorista")
        before = {key: self.window.fields[key].text() for key in asdict(FIXED)}
        QTest.mouseClick(self.window.clear_button, Qt.MouseButton.LeftButton)
        for key, value in before.items():
            self.assertEqual(self.window.fields[key].text(), value)
        self.assertEqual(self.window.sale_type.currentText(), "Mayorista")
        self.assertEqual(self.window.fields["gramos_filamento"].text(), "")
        for key in ("horas", "minutos", "insumos"):
            self.assertEqual(self.window.fields[key].text(), "0")

    def test_autosave_does_not_require_a_complete_piece(self):
        self.window.fields["precio_kwh"].setText("321,45")
        self.window.fields["multiplicador"].setText("3,5")
        QTest.qWait(650)
        settings, _ = self.store.load()
        self.assertEqual(settings.fixed.precio_kwh, D("321.45"))
        self.assertEqual(settings.multipliers["Personalizado"], D("3.5"))
        self.assertEqual(self.window.fields["gramos_filamento"].text(), "")

    def test_invalid_calculation_still_saves_valid_fixed_edits(self):
        self.window.fields["precio_kwh"].setText("456,78")
        self.click_calculate()
        self.assertTrue(self.window.fields["gramos_filamento"].error)
        self.assertEqual(self.store.load()[0].fixed.precio_kwh, D("456.78"))

    def test_hidden_invalid_custom_multiplier_does_not_block_presets(self):
        self.fill_example()
        self.window.sale_type.setCurrentText("Personalizado")
        self.window.fields["multiplicador"].setText("0")
        self.window.sale_type.setCurrentText("Mayorista")
        self.click_calculate()
        self.assertIsNotNone(self.window.last_result)
        self.assertEqual(self.window.last_result.total_cobrar, self.window.last_result.costo_total * 3)

    def test_keyboard_shortcut_calculates(self):
        self.fill_example()
        self.window.activateWindow()
        QTest.qWait(50)
        self.window.fields["gramos_filamento"].setFocus()
        QTest.keyClick(self.window.fields["gramos_filamento"], Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
        self.app.processEvents()
        self.assertIsNotNone(self.window.last_result)

    def test_reopen_restores_configuration_but_not_piece(self):
        self.fill_example()
        self.click_calculate()
        other = MainWindow(self.store)
        try:
            self.assertEqual(other.fields["precio_kg_filamento"].value(), 15000)
            self.assertEqual(other.fields["gramos_filamento"].text(), "")
            self.assertEqual(other.fields["horas"].text(), "0")
        finally:
            other.close()
            other.deleteLater()

    def test_save_error_is_reported_without_crashing(self):
        with patch.object(self.store, "save", side_effect=PermissionError):
            self.window.save_settings()
        self.assertIn("No se pudo guardar", self.window.footer.text())
        self.assertTrue(self.window.isVisible())

    def test_small_window_keeps_calculate_accessible(self):
        self.window.resize(940, 600)
        self.app.processEvents()
        self.assertTrue(self.window.calculate_button.isVisible())
        self.assertGreater(self.window.input_scroll.verticalScrollBar().maximum(), 0)


if __name__ == "__main__":
    unittest.main()
