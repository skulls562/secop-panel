import pytest
from rest_framework.test import APIClient

from panel.models import Proceso

URL = "/api/procesos/"


def ids(resp: object) -> set[str]:
    return {r["id_proceso"] for r in resp.json()["results"]}  # type: ignore[attr-defined]


@pytest.mark.django_db
def test_lista_paginada_con_envoltura(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    r = cliente.get(URL, {"page_size": 4})
    cuerpo = r.json()
    assert r.status_code == 200
    assert cuerpo["count"] == 6
    assert len(cuerpo["results"]) == 4
    assert cuerpo["next"] and cuerpo["previous"] is None
    assert cuerpo["results"][0]["entidad"]["nombre"]


@pytest.mark.django_db
def test_segunda_pagina(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    r = cliente.get(URL, {"page_size": 4, "page": 2})
    assert len(r.json()["results"]) == 2
    assert cliente.get(URL, {"page_size": 4, "page": 9}).status_code == 404


@pytest.mark.django_db
def test_tope_de_page_size(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    r = cliente.get(URL, {"page_size": 100000})
    assert r.status_code == 200
    assert len(r.json()["results"]) == 6  # nunca más de 100 por página (hay 6)
    from django.conf import settings

    assert settings.LIMITE_PAGINA_MAXIMO == 100


@pytest.mark.django_db
def test_busqueda_de_texto_ignora_tildes_y_mayusculas(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    assert ids(cliente.get(URL, {"q": "PAPELERIA"})) == {"CO1.REQ.0001", "CO1.REQ.0006"}
    assert ids(cliente.get(URL, {"q": "computo colegios"})) == {"CO1.REQ.0003"}  # busca en la descripción


@pytest.mark.django_db
def test_filtro_por_entidad_y_ciudad(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    assert len(ids(cliente.get(URL, {"entidad": "educacion"}))) == 3
    assert len(ids(cliente.get(URL, {"ciudad": "medellín"}))) == 3
    assert ids(cliente.get(URL, {"ciudad": "bogota", "q": "vigilancia"})) == {"CO1.REQ.0004"}
    eid = datos["a"].entidad_id
    assert len(ids(cliente.get(URL, {"entidad_id": eid}))) == 3


@pytest.mark.django_db
def test_filtro_por_rango_de_fechas(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    assert len(ids(cliente.get(URL, {"desde": "2026-12-01"}))) == 3
    assert len(ids(cliente.get(URL, {"hasta": "2026-11-30"}))) == 3
    assert ids(cliente.get(URL, {"desde": "2026-12-02", "hasta": "2026-12-02"})) == {
        "CO1.REQ.0002", "CO1.REQ.0004", "CO1.REQ.0005"
    }  # fmt: skip
    assert cliente.get(URL, {"desde": "2026-12-05", "hasta": "2026-12-01"}).json()["count"] == 0


@pytest.mark.django_db
def test_filtro_por_rango_de_valor(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    assert ids(cliente.get(URL, {"valor_min": 5000000})) == {"CO1.REQ.0002", "CO1.REQ.0003"}
    assert ids(cliente.get(URL, {"valor_max": 600000})) == {"CO1.REQ.0001"}
    assert ids(cliente.get(URL, {"valor_min": 700000, "valor_max": 3000000})) == {
        "CO1.REQ.0004",
        "CO1.REQ.0006",
    }


@pytest.mark.django_db
def test_filtro_por_tipo_y_estado(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    assert ids(cliente.get(URL, {"tipo": "obra"})) == {"CO1.REQ.0005"}
    assert ids(cliente.get(URL, {"estado": "adjudicado"})) == {"CO1.REQ.0004"}


@pytest.mark.django_db
def test_orden_por_valor_ascendente_y_descendente(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    def orden(clave: str) -> list[str]:
        resultados = cliente.get(URL, {"orden": clave, "valor_min": "0"}).json()["results"]
        return [r["id_proceso"] for r in resultados]

    asc, desc = orden("valor"), orden("-valor")
    assert asc[0] == "CO1.REQ.0001" and asc[-1] == "CO1.REQ.0003"
    assert desc[0] == "CO1.REQ.0003"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "params",
    [
        {"valor_min": -1},
        {"valor_max": "abc"},
        {"desde": "10/12/2026"},
        {"entidad_id": 0},
        {"orden": "contrasena"},
        {"q": "x" * 201},
    ],
)
def test_parametros_invalidos_devuelven_400_o_404(
    cliente: APIClient, datos: dict[str, Proceso], params: dict[str, str | int]
) -> None:
    r = cliente.get(URL, params)
    assert r.status_code in (400, 404)
    assert "Traceback" not in r.content.decode()


@pytest.mark.django_db
def test_inyeccion_sql_en_texto_no_rompe_ni_filtra(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    r = cliente.get(URL, {"q": "'; DROP TABLE panel_proceso; --", "entidad": "' OR '1'='1"})
    assert r.status_code == 200
    assert r.json()["count"] == 0
    assert Proceso.objects.count() == 6


@pytest.mark.django_db
def test_detalle_de_proceso(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    r = cliente.get(f"{URL}CO1.REQ.0003/")
    cuerpo = r.json()
    assert r.status_code == 200
    assert cuerpo["objeto"] == "Compra de computadores"
    assert cuerpo["entidad"]["nit"] == "890905211"
    assert "texto_norm" not in cuerpo


@pytest.mark.django_db
@pytest.mark.parametrize("ident", ["CO1.REQ.404", "..%2Fetc", "a b", "x" * 80])
def test_detalle_inexistente_o_invalido_da_404(
    cliente: APIClient, datos: dict[str, Proceso], ident: str
) -> None:
    assert cliente.get(f"{URL}{ident}/").status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete"])
def test_la_api_es_solo_lectura(cliente: APIClient, datos: dict[str, Proceso], metodo: str) -> None:
    assert getattr(cliente, metodo)(f"{URL}CO1.REQ.0001/", {}, format="json").status_code == 405
    assert getattr(cliente, metodo)(URL, {}, format="json").status_code == 405


@pytest.mark.django_db
def test_entidades_con_conteo_y_filtro(cliente: APIClient, datos: dict[str, Proceso]) -> None:
    r = cliente.get("/api/entidades/", {"ciudad": "bogota"})
    cuerpo = r.json()
    assert cuerpo["count"] == 1
    assert cuerpo["results"][0]["total_procesos"] == 3
    assert cliente.get("/api/entidades/", {"q": "alcaldia"}).json()["count"] == 1


@pytest.mark.django_db
def test_page_size_no_numerico_usa_el_valor_por_defecto(
    cliente: APIClient, datos: dict[str, Proceso]
) -> None:
    assert len(cliente.get(URL, {"page_size": "mucho"}).json()["results"]) == 6
