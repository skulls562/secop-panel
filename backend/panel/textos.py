"""Normalización y depuración de texto (sin dependencias de Django)."""

import re
import unicodedata

_CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_NUMERO_LARGO = re.compile(r"(?<!\d)\d(?:[\s.-]?\d){7,}(?!\d)")  # cédulas, teléfonos, cuentas
_ESPACIOS = re.compile(r"\s+")
# La fuente trae a veces guiones mal codificados (Windows-1252 leído como Latin-1): U+0096/U+0097.
_C1 = {0x96: "–", 0x97: "—", **{c: None for c in range(0x80, 0xA0) if c not in (0x96, 0x97)}}


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes y con espacios colapsados: sirve para buscar igual en SQLite y Postgres."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return _ESPACIOS.sub(" ", sin_tildes.lower()).strip()


def limpiar(texto: str | None) -> str:
    """Colapsa espacios y quita correos y números largos (posibles datos personales)."""
    if not texto:
        return ""
    texto = _CORREO.sub("[correo omitido]", texto)
    texto = _NUMERO_LARGO.sub("[número omitido]", texto)
    return _ESPACIOS.sub(" ", texto).strip()


def sin_controles(texto: str) -> str:
    """Repara los guiones mal codificados de la fuente y elimina el resto de controles C1."""
    return texto.translate(_C1)
