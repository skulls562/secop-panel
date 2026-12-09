"""Modelos del dominio: entidades contratantes y sus procesos de contratación."""

from django.db import models

from .textos import normalizar


class Entidad(models.Model):
    """Entidad pública contratante (dato institucional, no personal)."""

    nombre = models.CharField(max_length=300, unique=True)
    nombre_norm = models.CharField(max_length=300, db_index=True, editable=False)
    nit = models.CharField(max_length=30, blank=True)
    ciudad = models.CharField(max_length=80, db_index=True)
    ciudad_norm = models.CharField(max_length=80, db_index=True, editable=False)
    departamento = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "entidades"

    def __str__(self) -> str:
        return self.nombre

    def save(self, *args: object, **kwargs: object) -> None:
        self.nombre_norm = normalizar(self.nombre)
        self.ciudad_norm = normalizar(self.ciudad)
        super().save(*args, **kwargs)  # type: ignore[arg-type]


class Proceso(models.Model):
    """Proceso de contratación publicado en SECOP II."""

    id_proceso = models.CharField(max_length=40, unique=True)
    entidad = models.ForeignKey(Entidad, on_delete=models.PROTECT, related_name="procesos")
    objeto = models.TextField()
    descripcion = models.TextField(blank=True)
    # Texto normalizado (objeto + descripción) para búsqueda sin tildes ni mayúsculas.
    texto_norm = models.TextField(editable=False)
    fecha_publicacion = models.DateTimeField(db_index=True)
    fase = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=120, blank=True, db_index=True)
    modalidad = models.CharField(max_length=200, blank=True)
    tipo_contrato = models.CharField(max_length=200, blank=True, db_index=True)
    precio_base = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True, db_index=True)
    duracion = models.PositiveIntegerField(null=True, blank=True)
    unidad_duracion = models.CharField(max_length=40, blank=True)
    url = models.URLField(max_length=500, blank=True)

    class Meta:
        ordering = ["-fecha_publicacion", "id_proceso"]
        verbose_name_plural = "procesos"

    def __str__(self) -> str:
        return self.id_proceso

    def save(self, *args: object, **kwargs: object) -> None:
        self.texto_norm = normalizar(f"{self.objeto} {self.descripcion}")
        super().save(*args, **kwargs)  # type: ignore[arg-type]
