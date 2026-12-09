import pytest
from rest_framework.test import APIClient

from panel.models import Proceso

URL = "/api/estadisticas/"


@pytest.mark.django_db
def test_estadisticas_totales(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    t = cliente.get(URL).json()["totales"]
    assert t["procesos"] == 6
    assert t["entidades"] == 2
    assert float(t["valor_total"]) == 500000 + 9000000 + 20000000 + 3000000 + 750000
    assert float(t["valor_promedio"]) == (500000 + 9000000 + 20000000 + 3000000 + 750000) / 5  # ignora NULL


@pytest.mark.django_db
def test_estadisticas_por_entidad_ordenadas(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    por = cliente.get(URL).json()["por_entidad"]
    assert [e["total"] for e in por] == [3, 3]
    assert {e["entidad"] for e in por} == {"ALCALDÍA DE MEDELLÍN", "SECRETARÍA DE EDUCACIÓN DE BOGOTÁ"}


@pytest.mark.django_db
def test_estadisticas_por_mes_y_por_tipo(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    cuerpo = cliente.get(URL).json()
    assert [(m["mes"], m["total"]) for m in cuerpo["por_mes"]] == [("2026-11", 3), ("2026-12", 3)]
    tipos = {t["tipo"]: t["total"] for t in cuerpo["por_tipo"]}
    assert tipos == {"Suministros": 2, "Prestación de servicios": 2, "Compraventa": 1, "Obra": 1}


@pytest.mark.django_db
def test_estadisticas_respetan_los_filtros(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    cuerpo = cliente.get(URL, {"ciudad": "bogota", "desde": "2026-12-01"}).json()
    assert cuerpo["totales"]["procesos"] == 2
    assert [m["mes"] for m in cuerpo["por_mes"]] == ["2026-12"]


@pytest.mark.django_db
def test_estadisticas_sin_datos(cliente: APIClient) -> None:
    cuerpo = cliente.get(URL).json()
    assert cuerpo["totales"]["procesos"] == 0
    assert cuerpo["por_mes"] == [] and cuerpo["por_entidad"] == []


@pytest.mark.django_db
@pytest.mark.parametrize("params", [{"valor_min": "x"}, {"desde": "mañana"}, {"q": "y" * 300}])
def test_estadisticas_validan_parametros(cliente: APIClient, params: dict[str, str]) -> None:
    assert cliente.get(URL, params).status_code == 400


@pytest.mark.django_db
def test_salud_reporta_base_y_tamano(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    r = cliente.get("/api/salud/")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok", "base_de_datos": "sqlite", "procesos": 6}


def test_documentacion_y_esquema_openapi(cliente: APIClient) -> None:
    esquema = cliente.get("/api/schema/", {"format": "json"})
    assert esquema.status_code == 200
    rutas = esquema.json()["paths"]
    assert {"/api/procesos/", "/api/procesos/{id_proceso}/", "/api/estadisticas/", "/api/salud/"} <= set(
        rutas
    )
    assert cliente.get("/api/docs/").status_code == 200


@pytest.mark.django_db
def test_cabeceras_de_seguridad(cliente: APIClient) -> None:
    r = cliente.get("/api/salud/")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Referrer-Policy"] == "same-origin"
    assert r.headers["Cross-Origin-Opener-Policy"] == "same-origin"


@pytest.mark.django_db
def test_cors_solo_para_el_origen_del_front(cliente: APIClient) -> None:
    permitido = cliente.get("/api/salud/", HTTP_ORIGIN="http://localhost:3000")
    ajeno = cliente.get("/api/salud/", HTTP_ORIGIN="https://sitio-malo.example")
    assert permitido.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert "Access-Control-Allow-Origin" not in ajeno.headers
    assert "Access-Control-Allow-Credentials" not in permitido.headers


@pytest.mark.django_db
def test_host_no_permitido_se_rechaza(cliente: APIClient) -> None:
    assert cliente.get("/api/salud/", HTTP_HOST="evil.example").status_code == 400


def test_la_respuesta_es_solo_json(cliente: APIClient) -> None:
    r = cliente.get("/api/procesos/", HTTP_ACCEPT="text/html")
    assert r.headers["Content-Type"].startswith("application/json")
