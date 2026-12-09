"""Filtros de la API (validan tipos y rangos antes de tocar la base)."""

from decimal import Decimal

import django_filters as df
from django.db.models import QuerySet

from .models import Entidad, Proceso
from .textos import normalizar

VALOR_MAXIMO = Decimal("1e15")
MAX_LARGO_TEXTO = 200
FORMATO_FECHA = ["%Y-%m-%d"]  # solo ISO: evita ambigüedad día/mes


def _terminos(valor: str) -> list[str]:
    return [t for t in normalizar(valor[:MAX_LARGO_TEXTO]).split(" ") if t][:8]


class ProcesoFilter(df.FilterSet):
    q = df.CharFilter(method="filtrar_q", max_length=MAX_LARGO_TEXTO, label="Texto en objeto o descripción")
    entidad = df.CharFilter(
        method="filtrar_entidad", max_length=MAX_LARGO_TEXTO, label="Nombre de entidad (contiene)"
    )
    entidad_id = df.NumberFilter(field_name="entidad_id", min_value=1)
    ciudad = df.CharFilter(method="filtrar_ciudad", max_length=80)
    tipo = df.CharFilter(field_name="tipo_contrato", lookup_expr="iexact", max_length=200)
    estado = df.CharFilter(field_name="estado", lookup_expr="iexact", max_length=120)
    desde = df.DateFilter(
        field_name="fecha_publicacion", lookup_expr="date__gte", input_formats=FORMATO_FECHA
    )
    hasta = df.DateFilter(
        field_name="fecha_publicacion", lookup_expr="date__lte", input_formats=FORMATO_FECHA
    )
    valor_min = df.NumberFilter(
        field_name="precio_base", lookup_expr="gte", min_value=0, max_value=VALOR_MAXIMO
    )
    valor_max = df.NumberFilter(
        field_name="precio_base", lookup_expr="lte", min_value=0, max_value=VALOR_MAXIMO
    )
    orden = df.OrderingFilter(
        fields=(("fecha_publicacion", "fecha"), ("precio_base", "valor"), ("id_proceso", "id")),
        label="Orden (prefija con - para descendente)",
    )

    class Meta:
        model = Proceso
        fields: list[str] = []

    def filtrar_q(self, qs: QuerySet[Proceso], nombre: str, valor: str) -> QuerySet[Proceso]:
        for termino in _terminos(valor):
            qs = qs.filter(texto_norm__contains=termino)
        return qs

    def filtrar_entidad(self, qs: QuerySet[Proceso], nombre: str, valor: str) -> QuerySet[Proceso]:
        return qs.filter(entidad__nombre_norm__contains=normalizar(valor))

    def filtrar_ciudad(self, qs: QuerySet[Proceso], nombre: str, valor: str) -> QuerySet[Proceso]:
        return qs.filter(entidad__ciudad_norm__contains=normalizar(valor))

    def filter_queryset(self, queryset: QuerySet[Proceso]) -> QuerySet[Proceso]:
        qs = super().filter_queryset(queryset)
        desde, hasta = self.form.cleaned_data.get("desde"), self.form.cleaned_data.get("hasta")
        if desde and hasta and desde > hasta:
            return qs.none()
        return qs


class EntidadFilter(df.FilterSet):
    q = df.CharFilter(method="filtrar_q", max_length=MAX_LARGO_TEXTO)
    ciudad = df.CharFilter(method="filtrar_ciudad", max_length=80)

    class Meta:
        model = Entidad
        fields: list[str] = []

    def filtrar_q(self, qs: QuerySet[Entidad], nombre: str, valor: str) -> QuerySet[Entidad]:
        return qs.filter(nombre_norm__contains=normalizar(valor))

    def filtrar_ciudad(self, qs: QuerySet[Entidad], nombre: str, valor: str) -> QuerySet[Entidad]:
        return qs.filter(ciudad_norm__contains=normalizar(valor))
