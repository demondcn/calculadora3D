"""Configuración por usuario, escritura atómica y recuperación de archivos dañados."""

import json
import os
import tempfile
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from core.models import AppSettings, FixedCosts, ValidationError, validated_decimal


class SettingsStore:
    def __init__(self, path: Path | None = None):
        self.path = path if path is not None else Path(
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
        ) / "config.json"

    def load(self) -> tuple[AppSettings, str]:
        defaults = AppSettings()
        if not self.path.exists():
            return defaults, ""
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("version") != 1:
                raise ValueError("Formato desconocido")
            costs = raw.get("gastos_fijos", {})
            multipliers = raw.get("multiplicadores", {})
            if not isinstance(costs, dict) or not isinstance(multipliers, dict):
                raise ValueError("Configuración inválida")
        except OSError:
            return defaults, "No se pudo leer la configuración. Se usaron valores iniciales."
        except (ValueError, UnicodeError):
            suffix = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = self.path.with_name(f"config.danado-{suffix}.json")
            try:
                self.path.replace(backup)
                message = "Configuración dañada: se conservó una copia y se usaron valores iniciales."
            except OSError:
                message = "No se pudo recuperar la configuración. Se usaron valores iniciales."
            return defaults, message

        repaired = False
        valid_costs = asdict(defaults.fixed)
        valid_multipliers = defaults.multipliers.copy()
        for key in valid_costs:
            if key in costs:
                try:
                    valid_costs[key] = validated_decimal(costs[key], key)
                except ValidationError:
                    repaired = True
        for key in valid_multipliers:
            if key in multipliers:
                try:
                    valid_multipliers[key] = validated_decimal(multipliers[key], "multiplicador")
                except ValidationError:
                    repaired = True
        settings = AppSettings(FixedCosts(**valid_costs), valid_multipliers)
        warning = "Se corrigieron valores inválidos de la configuración." if repaired else ""
        return settings, warning

    def save(self, settings: AppSettings) -> None:
        payload = {
            "version": 1,
            "gastos_fijos": {key: str(value) for key, value in asdict(settings.fixed).items()},
            "multiplicadores": {key: str(value) for key, value in settings.multipliers.items()},
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.path.parent,
                prefix="config-", suffix=".tmp", delete=False,
            ) as handle:
                temp_path = Path(handle.name)
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, self.path)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
