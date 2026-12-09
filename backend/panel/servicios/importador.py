"""Convierte filas crudas de la fuente en modelos y los guarda (upsert idempotente)."""

import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

from django.db import transaction

from panel.models import Entidad, Proceso
from panel.textos import limpiar, normalizar, sin_controles

from .fuente import FilaCruda, FuenteSecop

log = logging.getLogger(__name__)
ZONA = ZoneInfo("America/Bogota")


@dataclass(frozen=True)
class ResultadoImportacion:
    por_ciudad: dict[str, int]
    descartadas: int

    @property
    def total(self) -> int:
        return sum(self.por_ciudad.values())


def _texto(valor: Any) -> str:
    return " ".join(sin_controles(str(valor)).split()) if valor is not None else ""


def _decimal(valor: Any) -> Decimal | None:
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        return None
    return numero if numero.is_finite() and 0 <= numero < Decimal("1e18") else None


def _entero(valor: Any) -> int | None:
    numero = _decimal(valor)
    return int(numero) if numero is not None and numero < 2**31 else None


def _fecha(valor: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(_texto(valor)).replace(tzinfo=ZONA)
    except ValueError:
        return None


def normalizar_fila(crudo: FilaCruda) -> dict[str, Any] | None:
    """Fila cruda -> dict tipado y depurado; None si faltan campos clave. Sin datos de proveedores."""
    id_proceso = _texto(crudo.get("id_del_proceso"))
    objeto = limpiar(_texto(crudo.get("nombre_del_procedimiento")))
    entidad = _texto(crudo.get("entidad"))
    fecha = _fecha(crudo.get("fecha_de_publicacion_del"))
    if not (id_proceso and objeto and entidad and fecha):
        return None
    url = crudo.get("urlproceso")
    enlace = url.get("url", "") if isinstance(url, dict) else ""
    return {
        "entidad": {
            "nombre": entidad,
            "nit": _texto(crudo.get("nit_entidad")),
            "ciudad": _texto(crudo.get("ciudad_entidad")),
            "departamento": _texto(crudo.get("departamento_entidad")),
        },
        "proceso": {
            "id_proceso": id_proceso,
            "objeto": objeto,
            "descripcion": limpiar(_texto(crudo.get("descripci_n_del_procedimiento"))),
            "fecha_publicacion": fecha,
            "fase": _texto(crudo.get("fase")),
            "estado": _texto(crudo.get("estado_del_procedimiento")),
            "modalidad": _texto(crudo.get("modalidad_de_contratacion")),
            "tipo_contrato": _texto(crudo.get("tipo_de_contrato")),
            "precio_base": _decimal(crudo.get("precio_base")),
            "duracion": _entero(crudo.get("duracion")),
            "unidad_duracion": _texto(crudo.get("unidad_de_duracion")),
            "url": enlace if isinstance(enlace, str) and enlace.startswith("https://") else "",
        },
    }


@transaction.atomic
def guardar(registros: list[dict[str, Any]]) -> int:
    """Upsert de entidades y procesos. Devuelve cuántos procesos quedaron escritos."""
    entidades: dict[str, Entidad] = {}
    for reg in registros:
        datos = reg["entidad"]
        if datos["nombre"] not in entidades:
            entidad, _ = Entidad.objects.update_or_create(
                nombre=datos["nombre"],
                defaults={k: v for k, v in datos.items() if k != "nombre"},
            )
            entidades[datos["nombre"]] = entidad
    procesos = []
    for reg in registros:
        datos = reg["proceso"]
        procesos.append(
            Proceso(
                entidad=entidades[reg["entidad"]["nombre"]],
                texto_norm=normalizar(f"{datos['objeto']} {datos['descripcion']}"),
                **datos,
            )
        )
    campos = [f.name for f in Proceso._meta.get_fields() if f.concrete and not f.primary_key]
    Proceso.objects.bulk_create(
        procesos,
        update_conflicts=True,
        unique_fields=["id_proceso"],
        update_fields=[c for c in campos if c != "id_proceso"],
    )
    return len(procesos)


def importar(fuente: FuenteSecop, ciudades: list[str], desde: str, max_filas: int) -> ResultadoImportacion:
    """Importa el cupo de cada ciudad desde la fuente. Idempotente (se puede repetir)."""
    cupo = max(1, max_filas // len(ciudades))
    por_ciudad: dict[str, int] = {}
    descartadas = 0
    for ciudad in ciudades:
        lote: list[dict[str, Any]] = []
        vistos: set[str] = set()
        for crudo in fuente.filas(ciudad, desde, cupo):
            reg = normalizar_fila(crudo)
            if reg is None or reg["proceso"]["id_proceso"] in vistos:
                descartadas += 1
                continue
            vistos.add(reg["proceso"]["id_proceso"])
            lote.append(reg)
        por_ciudad[ciudad] = guardar(lote) if lote else 0
        log.info("%s: %d procesos", ciudad, por_ciudad[ciudad])
    return ResultadoImportacion(por_ciudad=por_ciudad, descartadas=descartadas)
