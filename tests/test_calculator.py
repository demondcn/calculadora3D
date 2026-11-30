import unittest
from dataclasses import asdict, replace
from decimal import Decimal as D
from fractions import Fraction as F

from core.calculator import calculate_costs
from core.models import FixedCosts, Piece, ValidationError
from tests.examples import EXPECTED, FIXED, PIECE
from utils.currency import format_cop


class CalculatorTests(unittest.TestCase):
    def test_requested_validation_example(self):
        result = calculate_costs(FIXED, PIECE, D("4"))
        for key, expected in EXPECTED.items():
            with self.subTest(key=key):
                self.assertEqual(format_cop(getattr(result, key)), expected)

    def test_exact_time_and_wear_without_rounding(self):
        result = calculate_costs(FIXED, PIECE, D("4"))
        self.assertEqual(result.tiempo_horas, F(58, 3))
        self.assertEqual(result.desgaste_maquina, F(90625, 90))
        self.assertEqual(result.costo_total, F(100020695, 11250))

    def test_error_margin_excludes_wear_and_supplies(self):
        first = calculate_costs(FIXED, PIECE, 4)
        second = calculate_costs(replace(FIXED, precio_repuestos=D("500000")), replace(PIECE, insumos=D("2000")), 4)
        self.assertEqual(first.margen_error, second.margen_error)
        self.assertEqual(first.margen_error, F("583.984"))

    def test_marketplace_is_a_surcharge(self):
        result = calculate_costs(FIXED, PIECE, 4)
        self.assertEqual(result.precio_mercadolibre, result.total_cobrar * F(6, 5))

    def test_multipliers_including_custom(self):
        for multiplier in (D("4"), D("3"), D("5"), D("2.5"), D("3.5"), D("0.1")):
            with self.subTest(multiplier=multiplier):
                result = calculate_costs(FIXED, PIECE, multiplier)
                self.assertEqual(result.total_cobrar, result.costo_total * F(multiplier))

    def test_zero_costs_and_zero_time_are_valid(self):
        result = calculate_costs(FixedCosts(), Piece(), 1)
        self.assertTrue(all(value == 0 for value in asdict(result).values()))

    def test_zero_time_still_includes_material_and_supplies(self):
        result = calculate_costs(FIXED, Piece(0, 0, D("100"), D("200")), 1)
        self.assertEqual(result.costo_luz, 0)
        self.assertEqual(result.desgaste_maquina, 0)
        self.assertEqual(result.costo_total, 1820)

    def test_negative_fixed_inputs_are_rejected(self):
        for key in asdict(FIXED):
            with self.subTest(key=key), self.assertRaises(ValidationError) as caught:
                calculate_costs(replace(FIXED, **{key: D("-1")}), PIECE, 4)
            self.assertIn(key, caught.exception.errors)

    def test_invalid_piece_inputs_are_rejected(self):
        for key, value in (("horas", -1), ("horas", D("1.5")), ("minutos", -1), ("minutos", 60), ("minutos", D("2.5")), ("gramos_filamento", -1), ("insumos", -1)):
            with self.subTest(key=key, value=value), self.assertRaises(ValidationError):
                calculate_costs(FIXED, replace(PIECE, **{key: value}), 4)

    def test_zero_life_and_nonpositive_multipliers_rejected(self):
        with self.assertRaises(ValidationError):
            calculate_costs(replace(FIXED, horas_desgaste=D("0")), PIECE, 4)
        for multiplier in (0, -1):
            with self.subTest(multiplier=multiplier), self.assertRaises(ValidationError):
                calculate_costs(FIXED, PIECE, multiplier)

    def test_nonfinite_and_nonnumeric_values_rejected(self):
        for value in (D("NaN"), D("Infinity"), D("-Infinity"), "", "abc", None, True):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                calculate_costs(replace(FIXED, precio_kwh=value), PIECE, 4)

    def test_fractional_minute_energy_is_exact(self):
        fixed = replace(FIXED, precio_kwh=D("1000"), consumo_w=D("1000"))
        result = calculate_costs(fixed, Piece(0, 1, D("0")), 1)
        self.assertEqual(result.costo_luz, F(50, 3))


if __name__ == "__main__":
    unittest.main()
