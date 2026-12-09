"""Agregaciones SQL sobre un queryset ya filtrado."""

from decimal import Decimal
from typing import Any

from django.db.models import Avg, Count, QuerySet, Sum
from django.db.models.functions import TruncMonth

from .models import Proceso

TOP_ENTIDADES = 10
TOP_TIPOS = 8
CERO = Decimal("0")


def calcular(qs: QuerySet[Proceso]) -> dict[str, Any]:
    """Totales, top de entidades, serie mensual y reparto por tipo de contrato."""
    qs = qs.order_by()  # el orden de la lista no aporta a los agregados
    totales = qs.aggregate(
        procesos=Count("id"),
        entidades=Count("entidad_id", distinct=True),
        valor_total=Sum("precio_base"),
        valor_promedio=Avg("precio_base"),
    )
    por_entidad = (
        qs.values("entidad_id", "entidad__nombre")
        .annotate(total=Count("id"), valor_total=Sum("precio_base"))
        .order_by("-total", "entidad__nombre")[:TOP_ENTIDADES]
    )
    por_mes = (
        qs.annotate(mes=TruncMonth("fecha_publicacion"))
        .values("mes")
        .annotate(total=Count("id"), valor_total=Sum("precio_base"))
        .order_by("mes")
    )
    por_tipo = (
        qs.values("tipo_contrato").annotate(total=Count("id")).order_by("-total", "tipo_contrato")[:TOP_TIPOS]
    )
    return {
        "totales": {
            "procesos": totales["procesos"],
            "entidades": totales["entidades"],
            "valor_total": totales["valor_total"] or CERO,
            "valor_promedio": round(Decimal(totales["valor_promedio"] or 0), 2),
        },
        "por_entidad": [
            {
                "entidad_id": f["entidad_id"],
                "entidad": f["entidad__nombre"],
                "total": f["total"],
                "valor_total": f["valor_total"] or CERO,
            }
            for f in por_entidad
        ],
        "por_mes": [
            {"mes": f["mes"].strftime("%Y-%m"), "total": f["total"], "valor_total": f["valor_total"] or CERO}
            for f in por_mes
        ],
        "por_tipo": [{"tipo": f["tipo_contrato"] or "Sin dato", "total": f["total"]} for f in por_tipo],
    }
