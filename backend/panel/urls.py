from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import EntidadViewSet, EstadisticasView, ProcesoViewSet, SaludView

router = DefaultRouter()
router.include_root_view = False
router.register("procesos", ProcesoViewSet, basename="proceso")
router.register("entidades", EntidadViewSet, basename="entidad")

urlpatterns = [
    path("estadisticas/", EstadisticasView.as_view(), name="estadisticas"),
    path("salud/", SaludView.as_view(), name="salud"),
    *router.urls,
]
