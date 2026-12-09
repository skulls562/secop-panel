"""Puente MCP: cliente MCP real (en memoria) -> servidor -> ClientePanel -> API REST de Django."""

import json
from typing import Any

import httpx
import pytest
from mcp.client import Client
from rest_framework.test import APIClient

from mcp_bridge.cliente import ClientePanel, PanelError
from mcp_bridge.server import crear_servidor
from panel.models import Proceso

BASE = "http://panel.test/api"


def _panel_sobre_django() -> ClientePanel:
    """ClientePanel cuyo transporte HTTP despacha a la API REST real de Django (sin sockets)."""
    api = APIClient()

    def manejar(peticion: httpx.Request) -> httpx.Response:
        resp = api.get(peticion.url.path, dict(peticion.url.params))
        return httpx.Response(
            resp.status_code, content=resp.content, headers={"content-type": "application/json"}
        )

    return ClientePanel(BASE, httpx.Client(transport=httpx.MockTransport(manejar)))


def _datos(resultado: Any) -> dict[str, Any]:
    if resultado.structured_content:
        return dict(resultado.structured_content)
    return dict(json.loads("".join(getattr(c, "text", "") for c in resultado.content)))


@pytest.mark.django_db(transaction=True)
async def test_lista_las_herramientas_y_sus_esquemas(datos: dict[str, Proceso]) -> None:
    async with Client(crear_servidor(_panel_sobre_django())) as c:
        herramientas = {t.name: t for t in (await c.list_tools()).tools}
    assert set(herramientas) == {"buscar_procesos", "detalle_proceso", "estadisticas_entidad"}
    limite = herramientas["buscar_procesos"].input_schema["properties"]["limite"]
    assert limite["maximum"] == 20


@pytest.mark.django_db(transaction=True)
async def test_buscar_procesos_devuelve_resultados_reales(datos: dict[str, Proceso]) -> None:
    async with Client(crear_servidor(_panel_sobre_django())) as c:
        res = await c.call_tool("buscar_procesos", {"consulta": "papeleria", "ciudad": "Medellín"})
    cuerpo = _datos(res)
    assert not res.is_error
    assert cuerpo["total_encontrados"] == 2
    assert {p["id_proceso"] for p in cuerpo["procesos"]} == {"CO1.REQ.0001", "CO1.REQ.0006"}
    assert "descripcion" not in cuerpo["procesos"][0]


@pytest.mark.django_db(transaction=True)
async def test_limite_acota_la_salida(datos: dict[str, Proceso]) -> None:
    async with Client(crear_servidor(_panel_sobre_django())) as c:
        res = await c.call_tool("buscar_procesos", {"consulta": "de", "limite": 2})
    assert _datos(res)["devueltos"] == 2


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    "argumentos",
    [
        {"consulta": "a"},
        {"consulta": "x" * 500},
        {"consulta": "ok", "limite": 21},
        {"consulta": "ok", "desde": "ayer"},
        {"consulta": "ok", "valor_min": -5},
    ],
)
async def test_entradas_invalidas_se_rechazan_en_el_puente(argumentos: dict[str, Any]) -> None:
    llamadas: list[str] = []

    def manejar(peticion: httpx.Request) -> httpx.Response:
        llamadas.append(str(peticion.url))
        return httpx.Response(200, json={"count": 0, "results": []})

    panel = ClientePanel(BASE, httpx.Client(transport=httpx.MockTransport(manejar)))
    async with Client(crear_servidor(panel)) as c:
        res = await c.call_tool("buscar_procesos", argumentos)
    assert res.is_error
    assert llamadas == []  # ni siquiera llegó a la API


@pytest.mark.django_db(transaction=True)
async def test_detalle_y_error_de_inexistente(datos: dict[str, Proceso]) -> None:
    async with Client(crear_servidor(_panel_sobre_django())) as c:
        ok = await c.call_tool("detalle_proceso", {"id_proceso": "CO1.REQ.0003"})
        falta = await c.call_tool("detalle_proceso", {"id_proceso": "CO1.REQ.9999"})
        malo = await c.call_tool("detalle_proceso", {"id_proceso": "../../etc/passwd"})
    assert _datos(ok)["objeto"] == "Compra de computadores"
    assert falta.is_error and malo.is_error


@pytest.mark.django_db(transaction=True)
async def test_estadisticas_entidad(datos: dict[str, Proceso]) -> None:
    async with Client(crear_servidor(_panel_sobre_django())) as c:
        ok = await c.call_tool("estadisticas_entidad", {"entidad": "alcaldia de medellin"})
        vacio = await c.call_tool("estadisticas_entidad", {"entidad": "entidad inexistente"})
    cuerpo = _datos(ok)
    assert cuerpo["totales"]["procesos"] == 3
    assert [m["mes"] for m in cuerpo["por_mes"]] == ["2026-11", "2026-12"]
    assert vacio.is_error


async def test_si_la_api_cae_el_error_es_limpio() -> None:
    def caido(peticion: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=peticion)

    panel = ClientePanel(BASE, httpx.Client(transport=httpx.MockTransport(caido)))
    async with Client(crear_servidor(panel)) as c:
        res = await c.call_tool("buscar_procesos", {"consulta": "papeleria"})
    assert res.is_error
    assert "boom" not in json.dumps([getattr(x, "text", "") for x in res.content])


async def test_prompt_registrado() -> None:
    async with Client(crear_servidor(_panel_sobre_django())) as c:
        prompts = {p.name for p in (await c.list_prompts()).prompts}
        texto = await c.get_prompt("analizar_contratacion", {"tema": "vigilancia"})
    assert prompts == {"analizar_contratacion"}
    assert "vigilancia" in str(texto)


@pytest.mark.parametrize(
    ("estado", "fragmento"),
    [(404, "No se encontró"), (400, "rechazó"), (500, "estado 500")],
)
def test_cliente_traduce_codigos_http(estado: int, fragmento: str) -> None:
    panel = ClientePanel(BASE, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(estado))))
    with pytest.raises(PanelError, match=fragmento):
        panel.estadisticas()


def test_cliente_rechaza_cuerpo_no_objeto() -> None:
    panel = ClientePanel(
        BASE, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=[1])))
    )
    with pytest.raises(PanelError, match="inesperada"):
        panel.estadisticas()


def test_cliente_usa_url_del_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PANEL_API_URL", "http://otro.test/api/")
    visto: list[str] = []

    def manejar(peticion: httpx.Request) -> httpx.Response:
        visto.append(str(peticion.url))
        return httpx.Response(200, json={})

    ClientePanel(cliente=httpx.Client(transport=httpx.MockTransport(manejar))).estadisticas(
        entidad="x", tipo=None
    )
    assert visto == ["http://otro.test/api/estadisticas/?entidad=x"]
