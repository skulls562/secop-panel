"""Fábricas y fixtures compartidos."""

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from rest_framework.test import APIClient

from panel.models import Entidad, Proceso

BOGOTA = ZoneInfo("America/Bogota")


def hacer_entidad(nombre: str = "ALCALDÍA DE MEDELLÍN", ciudad: str = "Medellín") -> Entidad:
    return Entidad.objects.get_or_create(nombre=nombre, defaults={"ciudad": ciudad, "nit": "890905211"})[0]


def hacer_proceso(
    id_proceso: str,
    *,
    entidad: Entidad | None = None,
    objeto: str = "Suministro de papelería",
    descripcion: str = "",
    fecha: datetime | None = None,
    valor: str | None = "1000000",
    tipo: str = "Suministros",
    estado: str = "Publicado",
) -> Proceso:
    return Proceso.objects.create(
        id_proceso=id_proceso,
        entidad=entidad or hacer_entidad(),
        objeto=objeto,
        descripcion=descripcion,
        fecha_publicacion=fecha or datetime(2026, 11, 20, 10, 0, tzinfo=BOGOTA),
        tipo_contrato=tipo,
        estado=estado,
        precio_base=Decimal(valor) if valor is not None else None,
    )


@pytest.fixture
def cliente() -> APIClient:
    return APIClient()


@pytest.fixture
def datos(db: None) -> dict[str, Proceso]:
    """Seis procesos en dos ciudades, dos meses y varios tipos."""
    med = hacer_entidad("ALCALDÍA DE MEDELLÍN", "Medellín")
    bog = hacer_entidad("SECRETARÍA DE EDUCACIÓN DE BOGOTÁ", "Bogotá")
    nov, dic = datetime(2026, 11, 10, 9, 0, tzinfo=BOGOTA), datetime(2026, 12, 2, 15, 0, tzinfo=BOGOTA)
    return {
        "a": hacer_proceso(
            "CO1.REQ.0001", entidad=med, objeto="Suministro de papelería", fecha=nov, valor="500000"
        ),
        "b": hacer_proceso(
            "CO1.REQ.0002",
            entidad=med,
            objeto="Mantenimiento de ascensores",
            fecha=dic,
            valor="9000000",
            tipo="Prestación de servicios",
        ),
        "c": hacer_proceso(
            "CO1.REQ.0003",
            entidad=bog,
            objeto="Compra de computadores",
            descripcion="Equipos de cómputo para colegios",
            fecha=nov,
            valor="20000000",
            tipo="Compraventa",
        ),
        "d": hacer_proceso(
            "CO1.REQ.0004",
            entidad=bog,
            objeto="Servicio de vigilancia",
            fecha=dic,
            valor="3000000",
            tipo="Prestación de servicios",
            estado="Adjudicado",
        ),
        "e": hacer_proceso(
            "CO1.REQ.0005", entidad=bog, objeto="Obra civil de andenes", fecha=dic, valor=None, tipo="Obra"
        ),
        "f": hacer_proceso(
            "CO1.REQ.0006", entidad=med, objeto="Papelería institucional", fecha=nov, valor="750000"
        ),
    }
