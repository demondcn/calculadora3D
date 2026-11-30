import json
import tempfile
import unittest
from dataclasses import asdict, replace
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch

from core.models import AppSettings
from utils.settings import SettingsStore


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "preferences" / "config.json"
        self.store = SettingsStore(self.path)

    def test_first_start_defaults(self):
        settings, warning = self.store.load()
        self.assertEqual(settings, AppSettings())
        self.assertEqual(warning, "")

    def test_roundtrip_preserves_decimals_and_multipliers(self):
        defaults = AppSettings()
        settings = replace(defaults, fixed=replace(defaults.fixed, precio_kwh=D("863.610000001")), multipliers={**defaults.multipliers, "Personalizado": D("2.5")})
        self.store.save(settings)
        loaded, warning = self.store.load()
        self.assertEqual(settings, loaded)
        self.assertEqual(warning, "")
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(set(payload), {"version", "gastos_fijos", "multiplicadores"})
        self.assertNotIn("gramos_filamento", str(payload))

    def test_corrupt_json_is_backed_up(self):
        self.path.parent.mkdir()
        self.path.write_text("{roto", encoding="utf-8")
        settings, warning = self.store.load()
        self.assertEqual(settings, AppSettings())
        self.assertTrue(warning)
        backup, = self.path.parent.glob("config.danado-*.json")
        self.assertEqual(backup.read_text(encoding="utf-8"), "{roto")

    def test_invalid_persisted_values_fall_back_individually(self):
        self.store.save(AppSettings())
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        raw["gastos_fijos"]["horas_desgaste"] = "0"
        raw["gastos_fijos"]["precio_kwh"] = "250"
        raw["multiplicadores"]["Personalizado"] = "NaN"
        self.path.write_text(json.dumps(raw), encoding="utf-8")
        settings, warning = self.store.load()
        self.assertTrue(warning)
        self.assertEqual(settings.fixed.horas_desgaste, 2880)
        self.assertEqual(settings.fixed.precio_kwh, 250)
        self.assertEqual(settings.multipliers["Personalizado"], 4)

    def test_interrupted_save_keeps_previous_file(self):
        original = AppSettings()
        self.store.save(original)
        with patch("utils.settings.os.replace", side_effect=OSError("simulated")):
            with self.assertRaises(OSError):
                self.store.save(replace(original, fixed=replace(original.fixed, precio_kwh=D("1"))))
        self.assertEqual(self.store.load()[0], original)
        self.assertFalse(list(self.path.parent.glob("*.tmp")))

    def test_unreadable_file_returns_warning(self):
        self.store.save(AppSettings())
        with patch.object(Path, "read_text", side_effect=PermissionError):
            settings, warning = self.store.load()
        self.assertTrue(warning)
        self.assertEqual(settings, AppSettings())
