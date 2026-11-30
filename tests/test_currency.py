import unittest
from decimal import Decimal as D
from fractions import Fraction

from core.models import ValidationError
from utils.currency import format_cop, format_number
from utils.numbers import parse_number


class CurrencyTests(unittest.TestCase):
    def test_colombian_currency(self):
        for value, expected in (("120000", "$ 120.000"), ("85500", "$ 85.500"), ("1234567", "$ 1.234.567"), ("12456.78", "$ 12.456,78"), ("0", "$ 0"), ("1.005", "$ 1,01"), ("999.999", "$ 1.000"), ("-0.001", "$ 0"), ("-1.005", "$ -1,01")):
            with self.subTest(value=value):
                self.assertEqual(format_cop(D(value)), expected)

    def test_formatting_does_not_modify_exact_value(self):
        value = Fraction(1, 3)
        self.assertEqual(format_cop(value), "$ 0,33")
        self.assertEqual(value, Fraction(1, 3))

    def test_decimal_comma_and_dot(self):
        self.assertEqual(parse_number(" 863,61 ", "precio_kwh"), D("863.61"))
        self.assertEqual(parse_number("863.61", "precio_kwh"), D("863.61"))
        self.assertEqual(format_number(D("80000.000")), "80000")

    def test_missing_malformed_or_ambiguous_input(self):
        for value in ("", " ", "NaN", "Infinity", "1e3", "1.234,56", "12 000", "$ 50", "abc"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                parse_number(value, "precio_kwh")
