"""Interfaz de la fuente externa de datos. Permite simular datos.gov.co en pruebas."""

from collections.abc import Iterator, Mapping
from typing import Any, Protocol

FilaCruda = Mapping[str, Any]


class FuenteSecop(Protocol):
    """Cualquier origen capaz de entregar filas crudas de procesos de una ciudad."""

    def filas(self, ciudad: str, desde: str, maximo: int) -> Iterator[FilaCruda]:
        """Devuelve hasta `maximo` filas crudas publicadas desde `desde` (AAAA-MM-DD)."""
        ...


class FuenteError(RuntimeError):
    """La fuente externa no respondió o devolvió algo inesperado."""
