"""Cliente HTTP de la API REST del panel, con tiempos de espera y errores acotados."""

import os
from typing import Any

import httpx

URL_POR_DEFECTO = "http://localhost:8000/api"
TIMEOUT_S = 10.0


class PanelError(RuntimeError):
    """La API del panel no respondió como se esperaba (mensaje seguro de mostrar a un agente)."""


class ClientePanel:
    """Envoltura mínima sobre `httpx.Client`. Acepta un cliente inyectado para pruebas."""

    def __init__(self, base_url: str | None = None, cliente: httpx.Client | None = None) -> None:
        self._base = (base_url or os.environ.get("PANEL_API_URL", URL_POR_DEFECTO)).rstrip("/")
        self._cliente = cliente or httpx.Client(timeout=TIMEOUT_S, headers={"Accept": "application/json"})

    def _get(self, ruta: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        limpios = {k: v for k, v in (params or {}).items() if v is not None}
        try:
            resp = self._cliente.get(f"{self._base}{ruta}", params=limpios)
        except httpx.HTTPError as exc:
            raise PanelError("No se pudo contactar la API del panel.") from exc
        if resp.status_code == 404:
            raise PanelError("No se encontró lo solicitado.")
        if resp.status_code == 400:
            raise PanelError("La API rechazó los parámetros enviados.")
        if resp.status_code != 200:
            raise PanelError(f"La API del panel respondió con estado {resp.status_code}.")
        cuerpo = resp.json()
        if not isinstance(cuerpo, dict):
            raise PanelError("Respuesta inesperada de la API del panel.")
        return cuerpo

    def buscar_procesos(self, **filtros: Any) -> dict[str, Any]:
        return self._get("/procesos/", filtros)

    def detalle_proceso(self, id_proceso: str) -> dict[str, Any]:
        return self._get(f"/procesos/{id_proceso}/")

    def estadisticas(self, **filtros: Any) -> dict[str, Any]:
        return self._get("/estadisticas/", filtros)
