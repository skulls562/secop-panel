"""Configuración por entorno y arranque real del servidor MCP por stdio."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest
from django.core.exceptions import ImproperlyConfigured
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

RAIZ = Path(__file__).resolve().parents[1]


def cargar_settings(monkeypatch: pytest.MonkeyPatch, **entorno: str) -> ModuleType:
    for clave in ("DJANGO_SECRET_KEY", "DJANGO_DEBUG", "DJANGO_HTTPS"):
        monkeypatch.delenv(clave, raising=False)
    for clave, valor in entorno.items():
        monkeypatch.setenv(clave, valor)
    spec = importlib.util.spec_from_file_location("settings_aislado", RAIZ / "config" / "settings.py")
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_sin_clave_en_produccion_no_arranca(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ImproperlyConfigured, match="DJANGO_SECRET_KEY"):
        cargar_settings(monkeypatch)


def test_en_desarrollo_genera_clave_efimera(monkeypatch: pytest.MonkeyPatch) -> None:
    a = cargar_settings(monkeypatch, DJANGO_DEBUG="1")
    b = cargar_settings(monkeypatch, DJANGO_DEBUG="1")
    assert a.DEBUG and len(a.SECRET_KEY) >= 50 and a.SECRET_KEY != b.SECRET_KEY


def test_https_activa_hsts_y_redireccion(monkeypatch: pytest.MonkeyPatch) -> None:
    s = cargar_settings(monkeypatch, DJANGO_SECRET_KEY="x" * 50, DJANGO_HTTPS="true")
    assert s.SECURE_SSL_REDIRECT and s.SECURE_HSTS_SECONDS == 31536000
    assert "*" not in s.CORS_ALLOWED_ORIGINS and not s.CORS_ALLOW_CREDENTIALS


async def test_servidor_mcp_arranca_por_stdio_como_proceso_real() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_bridge"],
        env={"PANEL_API_URL": "http://127.0.0.1:9/api"},
        cwd=str(RAIZ),
    )
    async with Client(params) as c:
        nombres = {t.name for t in (await c.list_tools()).tools}
        res = await c.call_tool("buscar_procesos", {"consulta": "papeleria"})
    assert nombres == {"buscar_procesos", "detalle_proceso", "estadisticas_entidad"}
    assert res.is_error  # API inalcanzable: error limpio, no un traceback
