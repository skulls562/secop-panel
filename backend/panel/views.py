"""Vistas de la API REST (solo lectura)."""

from django.db import connection
from django.db.models import Count, QuerySet
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from . import estadisticas
from .filters import EntidadFilter, ProcesoFilter
from .models import Entidad, Proceso
from .serializers import (
    EntidadSerializer,
    EstadisticasSerializer,
    ProcesoDetalleSerializer,
    ProcesoListaSerializer,
    SaludSerializer,
)


class ProcesoViewSet(viewsets.ReadOnlyModelViewSet[Proceso]):
    """Lista paginada y filtrable de procesos, y detalle por `id_proceso`."""

    queryset = Proceso.objects.select_related("entidad")
    filterset_class = ProcesoFilter
    lookup_field = "id_proceso"
    lookup_value_regex = r"[A-Za-z0-9._-]{3,40}"

    def get_serializer_class(self) -> type[BaseSerializer[Proceso]]:
        return ProcesoDetalleSerializer if self.action == "retrieve" else ProcesoListaSerializer


class EntidadViewSet(viewsets.ReadOnlyModelViewSet[Entidad]):
    """Entidades con su número de procesos."""

    queryset = Entidad.objects.annotate(total_procesos=Count("procesos")).order_by(
        "-total_procesos", "nombre"
    )
    serializer_class = EntidadSerializer
    filterset_class = EntidadFilter


class EstadisticasView(APIView):
    """Agregados por entidad, mes y tipo; acepta los mismos filtros que /procesos/."""

    @extend_schema(
        responses=EstadisticasSerializer,
        parameters=[
            OpenApiParameter(name=n, required=False, type=str)
            for n in (
                "q",
                "entidad",
                "entidad_id",
                "ciudad",
                "tipo",
                "estado",
                "desde",
                "hasta",
                "valor_min",
                "valor_max",
            )
        ],
    )
    def get(self, request: Request) -> Response:
        filtro = ProcesoFilter(request.query_params, queryset=Proceso.objects.all())
        if not filtro.is_valid():
            raise ValidationError(filtro.errors)
        qs: QuerySet[Proceso] = filtro.qs
        return Response(EstadisticasSerializer(estadisticas.calcular(qs)).data)


class SaludView(APIView):
    """Healthcheck: comprueba la conexión a la base y devuelve el tamaño de los datos."""

    throttle_classes: list[type] = []

    @extend_schema(responses=SaludSerializer)
    def get(self, request: Request) -> Response:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return Response(
            {"estado": "ok", "base_de_datos": connection.vendor, "procesos": Proceso.objects.count()}
        )
