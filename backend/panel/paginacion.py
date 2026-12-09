"""Paginación con tope duro para que nadie pida la tabla completa de una vez."""

from django.conf import settings
from rest_framework.pagination import PageNumberPagination


class PaginacionPanel(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = settings.LIMITE_PAGINA_MAXIMO
