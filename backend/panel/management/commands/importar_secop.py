"""`manage.py importar_secop`: descarga procesos reales de SECOP II desde datos.gov.co."""

import re
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from panel.servicios.fuente import FuenteError
from panel.servicios.importador import importar
from panel.servicios.socrata import CIUDADES, SocrataHttp


class Command(BaseCommand):
    help = "Importa procesos de SECOP II (Medellín y Bogotá) desde la API Socrata de datos.gov.co."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--desde", default="2026-01-01", help="fecha mínima AAAA-MM-DD")
        parser.add_argument("--max-filas", type=int, default=5000, help="tope total de filas")
        parser.add_argument("--ciudades", nargs="+", default=list(CIUDADES), choices=list(CIUDADES))

    def handle(self, *args: Any, **opciones: Any) -> None:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", opciones["desde"]):
            raise CommandError("--desde debe tener el formato AAAA-MM-DD")
        if not 1 <= opciones["max_filas"] <= 200_000:
            raise CommandError("--max-filas debe estar entre 1 y 200000")
        fuente = SocrataHttp(settings.SOCRATA_URL, token=settings.SOCRATA_APP_TOKEN)
        try:
            res = importar(fuente, opciones["ciudades"], opciones["desde"], opciones["max_filas"])
        except FuenteError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            self.style.SUCCESS(
                f"Importados {res.total} procesos {res.por_ciudad}; descartadas {res.descartadas}."
            )
        )
