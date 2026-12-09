"""Serializadores (solo lectura)."""

from rest_framework import serializers

from .models import Entidad, Proceso


class EntidadSerializer(serializers.ModelSerializer[Entidad]):
    total_procesos = serializers.IntegerField(read_only=True)

    class Meta:
        model = Entidad
        fields = ["id", "nombre", "nit", "ciudad", "departamento", "total_procesos"]


class EntidadResumenSerializer(serializers.ModelSerializer[Entidad]):
    class Meta:
        model = Entidad
        fields = ["id", "nombre", "ciudad"]


class ProcesoListaSerializer(serializers.ModelSerializer[Proceso]):
    entidad = EntidadResumenSerializer(read_only=True)
    descripcion = serializers.SerializerMethodField()

    class Meta:
        model = Proceso
        fields = [
            "id_proceso", "entidad", "objeto", "descripcion", "fecha_publicacion",
            "estado", "modalidad", "tipo_contrato", "precio_base",
        ]  # fmt: skip

    def get_descripcion(self, obj: Proceso) -> str:
        texto = obj.descripcion
        return texto if len(texto) <= 300 else texto[:299] + "…"


class EntidadDetalleSerializer(serializers.ModelSerializer[Entidad]):
    class Meta:
        model = Entidad
        fields = ["id", "nombre", "nit", "ciudad", "departamento"]


class ProcesoDetalleSerializer(serializers.ModelSerializer[Proceso]):
    entidad = EntidadDetalleSerializer(read_only=True)

    class Meta:
        model = Proceso
        fields = [
            "id_proceso", "entidad", "objeto", "descripcion", "fecha_publicacion", "fase",
            "estado", "modalidad", "tipo_contrato", "precio_base", "duracion",
            "unidad_duracion", "url",
        ]  # fmt: skip


class _PorEntidad(serializers.Serializer[dict[str, object]]):
    entidad_id = serializers.IntegerField()
    entidad = serializers.CharField()
    total = serializers.IntegerField()
    valor_total = serializers.DecimalField(max_digits=24, decimal_places=2)


class _PorMes(serializers.Serializer[dict[str, object]]):
    mes = serializers.CharField()
    total = serializers.IntegerField()
    valor_total = serializers.DecimalField(max_digits=24, decimal_places=2)


class _PorTipo(serializers.Serializer[dict[str, object]]):
    tipo = serializers.CharField()
    total = serializers.IntegerField()


class _Totales(serializers.Serializer[dict[str, object]]):
    procesos = serializers.IntegerField()
    entidades = serializers.IntegerField()
    valor_total = serializers.DecimalField(max_digits=24, decimal_places=2)
    valor_promedio = serializers.DecimalField(max_digits=24, decimal_places=2)


class EstadisticasSerializer(serializers.Serializer[dict[str, object]]):
    totales = _Totales()
    por_entidad = _PorEntidad(many=True)
    por_mes = _PorMes(many=True)
    por_tipo = _PorTipo(many=True)


class SaludSerializer(serializers.Serializer[dict[str, object]]):
    estado = serializers.CharField()
    base_de_datos = serializers.CharField()
    procesos = serializers.IntegerField()
