import pytest
from django.db import IntegrityError

from panel.models import Entidad, Proceso
from panel.textos import limpiar, normalizar, sin_controles
from tests.conftest import hacer_entidad, hacer_proceso


@pytest.mark.django_db
def test_entidad_guarda_nombres_normalizados() -> None:
    e = hacer_entidad("ALCALDÍA DE MEDELLÍN", "Medellín")
    assert e.nombre_norm == "alcaldia de medellin"
    assert e.ciudad_norm == "medellin"
    assert str(e) == "ALCALDÍA DE MEDELLÍN"


@pytest.mark.django_db
def test_proceso_construye_texto_normalizado() -> None:
    p = hacer_proceso("CO1.REQ.1", objeto="Compra de CÓMPUTO", descripcion="Para Colegios")
    assert p.texto_norm == "compra de computo para colegios"
    assert str(p) == "CO1.REQ.1"


@pytest.mark.django_db
def test_id_proceso_es_unico() -> None:
    hacer_proceso("CO1.REQ.1")
    with pytest.raises(IntegrityError):
        hacer_proceso("CO1.REQ.1")


@pytest.mark.django_db
def test_orden_por_defecto_es_fecha_descendente(datos: dict[str, Proceso]) -> None:
    ids = list(Proceso.objects.values_list("id_proceso", flat=True))
    assert ids[0] in {"CO1.REQ.0002", "CO1.REQ.0004", "CO1.REQ.0005"}
    assert ids[-1] in {"CO1.REQ.0001", "CO1.REQ.0003", "CO1.REQ.0006"}


@pytest.mark.django_db
def test_proteger_borrado_de_entidad_con_procesos() -> None:
    p = hacer_proceso("CO1.REQ.9")
    with pytest.raises(Exception, match="protected"):
        Entidad.objects.get(pk=p.entidad_id).delete()


def test_normalizar_quita_tildes_y_colapsa_espacios() -> None:
    assert normalizar("  Educación   Física ÑANDÚ ") == "educacion fisica nandu"


def test_limpiar_elimina_correos_y_numeros_largos() -> None:
    texto = "Contactar a juan@correo.co o al 3001234567 por el contrato 2026"
    assert limpiar(texto) == "Contactar a [correo omitido] o al [número omitido] por el contrato 2026"


def test_limpiar_respeta_ids_cortos_y_vacios() -> None:
    assert limpiar("Proceso CO1.REQ.9400610 de 4 días") == "Proceso CO1.REQ.9400610 de 4 días"
    assert limpiar(None) == ""


def test_sin_controles_repara_guiones_y_quita_controles_c1() -> None:
    assert sin_controles("Rama Judicial  Dirección") == "Rama Judicial – Dirección"
    assert sin_controles("ab") == "a—b"
