import json
from collections.abc import Iterator
from io import StringIO
from typing import Any

import httpx
import pytest
import respx
from django.core.management import call_command
from django.core.management.base import CommandError

from panel.models import Entidad, Proceso
from panel.servicios import importador
from panel.servicios.fuente import FilaCruda, FuenteError
from panel.servicios.socrata import MAX_REINTENTOS, SocrataHttp

URL = "https://socrata.test/resource/x.json"


def fila(i: int = 1, /, **extra: Any) -> dict[str, Any]:
    base = {
        "entidad": "ALCALDÍA DE PRUEBA", "nit_entidad": "800100200", "departamento_entidad": "Antioquia",
        "ciudad_entidad": "Medellín", "id_del_proceso": f"CO1.REQ.{1000 + i}",
        "nombre_del_procedimiento": f"Suministro de insumos {i}",
        "descripci_n_del_procedimiento": "Insumos varios",
        "fecha_de_publicacion_del": "2026-11-20T16:25:19.295", "fase": "Presentación de oferta",
        "estado_del_procedimiento": "Publicado", "modalidad_de_contratacion": "Mínima cuantía",
        "tipo_de_contrato": "Suministros", "precio_base": "8437500", "duracion": "4",
        "unidad_de_duracion": "día(s)",
        "urlproceso": {"url": "https://community.secop.gov.co/Public/x?noticeUID=CO1.NTC.1"},
    }  # fmt: skip
    return {**base, **extra}


class FuenteFalsa:
    """Simula datos.gov.co: devuelve las filas dadas para cada ciudad pedida."""

    def __init__(self, por_ciudad: dict[str, list[FilaCruda]]) -> None:
        self.por_ciudad = por_ciudad
        self.pedidos: list[tuple[str, str, int]] = []

    def filas(self, ciudad: str, desde: str, maximo: int) -> Iterator[FilaCruda]:
        self.pedidos.append((ciudad, desde, maximo))
        yield from self.por_ciudad.get(ciudad, [])[:maximo]


def test_normalizar_fila_completa() -> None:
    reg = importador.normalizar_fila(fila())
    assert reg is not None
    assert reg["proceso"]["precio_base"] == 8437500
    assert reg["proceso"]["duracion"] == 4
    assert reg["proceso"]["fecha_publicacion"].utcoffset().total_seconds() == -5 * 3600
    assert reg["entidad"]["ciudad"] == "Medellín"
    assert reg["proceso"]["url"].startswith("https://")


def test_normalizar_fila_no_arrastra_datos_de_proveedores() -> None:
    reg = importador.normalizar_fila(
        fila(nombre_del_proveedor="Persona Natural", nit_del_proveedor_adjudicado="123")
    )
    assert reg is not None
    assert "Persona Natural" not in json.dumps(reg, default=str)


@pytest.mark.parametrize(
    "faltante", ["id_del_proceso", "nombre_del_procedimiento", "entidad", "fecha_de_publicacion_del"]
)
def test_normalizar_fila_descarta_si_falta_un_campo_clave(faltante: str) -> None:
    assert importador.normalizar_fila(fila(**{faltante: ""})) is None


def test_normalizar_fila_depura_valores_raros() -> None:
    reg = importador.normalizar_fila(
        fila(
            precio_base="NaN",
            duracion="-3",
            fecha_de_publicacion_del="2026-11-20T10:00:00",
            urlproceso={"url": "http://inseguro.test"},
            descripci_n_del_procedimiento="Escribir a ana@x.co",
        )
    )
    assert reg is not None
    assert reg["proceso"]["precio_base"] is None and reg["proceso"]["duracion"] is None
    assert reg["proceso"]["url"] == ""
    assert "ana@x.co" not in reg["proceso"]["descripcion"]
    assert importador.normalizar_fila(fila(fecha_de_publicacion_del="no-es-fecha")) is None


@pytest.mark.django_db
def test_importar_guarda_y_es_idempotente() -> None:
    fuente = FuenteFalsa(
        {
            "Medellín": [fila(1), fila(2), fila(2)],
            "Bogotá": [fila(3, ciudad_entidad="Bogotá", entidad="OTRA")],
        }
    )
    primera = importador.importar(fuente, ["Medellín", "Bogotá"], "2026-11-01", 100)
    segunda = importador.importar(fuente, ["Medellín", "Bogotá"], "2026-11-01", 100)
    assert primera.por_ciudad == {"Medellín": 2, "Bogotá": 1} and primera.descartadas == 1
    assert primera.total == 3 and segunda.total == 3
    assert Proceso.objects.count() == 3 and Entidad.objects.count() == 2


@pytest.mark.django_db
def test_importar_actualiza_filas_existentes() -> None:
    importador.importar(FuenteFalsa({"Medellín": [fila(1)]}), ["Medellín"], "2026-11-01", 10)
    importador.importar(
        FuenteFalsa({"Medellín": [fila(1, estado_del_procedimiento="Adjudicado")]}),
        ["Medellín"],
        "2026-11-01",
        10,
    )
    assert Proceso.objects.get(id_proceso="CO1.REQ.1001").estado == "Adjudicado"


@pytest.mark.django_db
def test_importar_reparte_el_cupo_entre_ciudades() -> None:
    fuente = FuenteFalsa({})
    importador.importar(fuente, ["Medellín", "Bogotá"], "2026-11-01", 100)
    assert [p[2] for p in fuente.pedidos] == [50, 50]


@respx.mock
def test_socrata_pide_solo_campos_de_proceso_y_filtra_en_origen() -> None:
    ruta = respx.get(URL).mock(return_value=httpx.Response(200, json=[fila(1), fila(2)]))
    src = SocrataHttp(URL, httpx.Client(), dormir=lambda s: None)
    assert len(list(src.filas("Medellín", "2026-11-01", 3))) == 2  # página corta: termina sin pedir otra
    assert ruta.call_count == 1
    params = ruta.calls[0].request.url.params
    assert "proveedor" not in params["$select"]
    assert "MEDELL" in params["$where"] and "2026-11-01" in params["$where"]
    assert params["$limit"] == "3"


@respx.mock
def test_socrata_reintenta_ante_503_y_se_recupera() -> None:
    ruta = respx.get(URL).mock(
        side_effect=[httpx.Response(503), httpx.Response(429), httpx.Response(200, json=[fila(1)])]
    )
    esperas: list[float] = []
    src = SocrataHttp(URL, httpx.Client(), dormir=esperas.append)
    assert len(list(src.filas("Bogotá", "2026-11-01", 5))) == 1
    assert ruta.call_count == 3 and esperas == [1.0, 2.0]


@respx.mock
def test_socrata_agota_reintentos() -> None:
    ruta = respx.get(URL).mock(side_effect=httpx.ConnectError("sin red"))
    src = SocrataHttp(URL, httpx.Client(), dormir=lambda s: None)
    with pytest.raises(FuenteError, match="no respondió"):
        list(src.filas("Medellín", "2026-11-01", 5))
    assert ruta.call_count == MAX_REINTENTOS


@respx.mock
def test_socrata_rechaza_respuesta_que_no_es_lista() -> None:
    respx.get(URL).mock(return_value=httpx.Response(200, json={"error": True}))
    with pytest.raises(FuenteError):
        list(SocrataHttp(URL, httpx.Client(), dormir=lambda s: None).filas("Medellín", "2026-11-01", 5))


@respx.mock
def test_socrata_pagina_cuando_hay_mas_de_una_pagina() -> None:
    pagina = [fila(i) for i in range(1000)]
    ruta = respx.get(URL).mock(
        side_effect=[httpx.Response(200, json=pagina), httpx.Response(200, json=[fila(2000)])]
    )
    pausas: list[float] = []
    assert (
        len(
            list(SocrataHttp(URL, httpx.Client(), dormir=pausas.append).filas("Medellín", "2026-11-01", 1500))
        )
        == 1001
    )
    assert ruta.call_count == 2 and pausas == [0.5]


@pytest.mark.parametrize(("ciudad", "desde"), [("Cali", "2026-01-01"), ("Medellín", "2026-01-01' OR 1=1 --")])
def test_socrata_valida_ciudad_y_fecha_antes_de_consultar(ciudad: str, desde: str) -> None:
    with pytest.raises(ValueError, match="no válidas"):
        list(SocrataHttp(URL, httpx.Client()).filas(ciudad, desde, 5))


@pytest.mark.django_db
def test_comando_cargar_semilla() -> None:
    salida = StringIO()
    call_command("cargar_semilla", stdout=salida)
    assert "60 procesos" in salida.getvalue()
    assert Proceso.objects.count() == 60 and Entidad.objects.count() == 60
    assert Proceso.objects.filter(entidad__ciudad="Bogotá").count() == 30
    call_command("cargar_semilla", stdout=StringIO())
    assert Proceso.objects.count() == 60  # idempotente


@pytest.mark.django_db
def test_comando_importar_secop_con_fuente_simulada(monkeypatch: pytest.MonkeyPatch) -> None:
    fuente = FuenteFalsa({"Medellín": [fila(1)], "Bogotá": [fila(2, ciudad_entidad="Bogotá")]})
    monkeypatch.setattr("panel.management.commands.importar_secop.SocrataHttp", lambda *a, **k: fuente)
    salida = StringIO()
    call_command("importar_secop", "--desde", "2026-11-01", "--max-filas", "10", stdout=salida)
    assert "Importados 2 procesos" in salida.getvalue()
    assert fuente.pedidos[0] == ("Medellín", "2026-11-01", 5)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "argumentos", [["--desde", "ayer"], ["--max-filas", "0"], ["--max-filas", "999999999"]]
)
def test_comando_importar_secop_valida_argumentos(argumentos: list[str]) -> None:
    with pytest.raises(CommandError):
        call_command("importar_secop", *argumentos)


@pytest.mark.django_db
def test_comando_importar_secop_reporta_fallo_de_la_fuente(monkeypatch: pytest.MonkeyPatch) -> None:
    class Rota:
        def filas(self, ciudad: str, desde: str, maximo: int) -> Iterator[FilaCruda]:
            raise FuenteError("sin servicio")
            yield {}  # pragma: no cover

    monkeypatch.setattr("panel.management.commands.importar_secop.SocrataHttp", lambda *a, **k: Rota())
    with pytest.raises(CommandError, match="sin servicio"):
        call_command("importar_secop")
