"""`manage.py cargar_semilla`: carga un conjunto pequeño y reproducible de procesos reales."""

import json
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand

from panel.servicios.importador import guardar, normalizar_fila

RUTA_SEMILLA = Path(__file__).resolve().parents[2] / "semilla" / "procesos_semilla.json"


class Command(BaseCommand):
    help = "Carga 60 procesos reales de SECOP II (30 Medellín, 30 Bogotá) incluidos en el repo."

    def handle(self, *args: Any, **opciones: Any) -> None:
        crudas = json.loads(RUTA_SEMILLA.read_text(encoding="utf-8"))
        registros = [r for r in map(normalizar_fila, crudas) if r is not None]
        total = guardar(registros)
        self.stdout.write(self.style.SUCCESS(f"Semilla cargada: {total} procesos."))
