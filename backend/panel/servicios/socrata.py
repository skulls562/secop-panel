"""Cliente de la API Socrata de datos.gov.co (SECOP II - Procesos, dataset p6dx-8zbt).

Solo se piden campos de proceso y entidad: NO se descargan campos de proveedores adjudicados.
"""

import logging
import re
import time
from collections.abc import Callable, Iterator, Mapping
from typing import Any

import httpx

from .fuente import FilaCruda, FuenteError

log = logging.getLogger(__name__)

CIUDADES: dict[str, str] = {"Medellín": "MEDELL", "Bogotá": "BOGOT"}
CAMPOS = (
    "entidad,nit_entidad,departamento_entidad,ciudad_entidad,id_del_proceso,"
    "nombre_del_procedimiento,descripci_n_del_procedimiento,fecha_de_publicacion_del,fase,"
    "estado_del_procedimiento,modalidad_de_contratacion,tipo_de_contrato,precio_base,duracion,"
    "unidad_de_duracion,urlproceso"
)
TAMANO_PAGINA = 1000
MAX_REINTENTOS = 5
CODIGOS_REINTENTABLES = frozenset({429, 500, 502, 503, 504})
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

Dormir = Callable[[float], None]


class SocrataHttp:
    """Implementación real de `FuenteSecop` con reintentos y backoff exponencial."""

    def __init__(
        self,
        url: str,
        cliente: httpx.Client | None = None,
        token: str = "",
        dormir: Dormir = time.sleep,
        pausa: float = 0.5,
    ) -> None:
        cabeceras = {"User-Agent": "secop-panel/0.1 (demo educativa)"}
        if token:
            cabeceras["X-App-Token"] = token
        self._url = url
        self._cliente = cliente or httpx.Client(headers=cabeceras, timeout=60)
        self._dormir = dormir
        self._pausa = pausa

    def _descargar(self, params: Mapping[str, str | int]) -> list[dict[str, Any]]:
        ultimo: Exception | None = None
        for intento in range(MAX_REINTENTOS):
            try:
                resp = self._cliente.get(self._url, params=dict(params))
                if resp.status_code in CODIGOS_REINTENTABLES:
                    raise httpx.HTTPStatusError(
                        f"HTTP {resp.status_code}", request=resp.request, response=resp
                    )
                resp.raise_for_status()
                datos = resp.json()
                if not isinstance(datos, list):
                    raise FuenteError(f"Respuesta inesperada de Socrata: {type(datos).__name__}")
                return datos
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                ultimo = exc
                espera = min(2.0**intento, 30.0)
                log.warning("Socrata: intento %d falló (%s); reintento en %.0fs", intento + 1, exc, espera)
                self._dormir(espera)
        raise FuenteError(f"Socrata no respondió tras {MAX_REINTENTOS} intentos") from ultimo

    def filas(self, ciudad: str, desde: str, maximo: int) -> Iterator[FilaCruda]:
        patron = CIUDADES.get(ciudad)
        if patron is None or not _FECHA.match(desde):
            raise ValueError("Ciudad o fecha no válidas para la consulta a Socrata.")
        donde = f"fecha_de_publicacion_del >= '{desde}T00:00:00' AND upper(ciudad_entidad) like '%{patron}%'"
        entregadas = 0
        while entregadas < maximo:
            limite = min(TAMANO_PAGINA, maximo - entregadas)
            pagina = self._descargar(
                {
                    "$select": CAMPOS,
                    "$where": donde,
                    "$order": "fecha_de_publicacion_del DESC, id_del_proceso",
                    "$limit": limite,
                    "$offset": entregadas,
                }
            )
            yield from pagina
            entregadas += len(pagina)
            if len(pagina) < limite:
                return
            self._dormir(self._pausa)
