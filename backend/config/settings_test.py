"""Ajustes para pruebas: base en memoria y sin límite de tasa."""

import os

os.environ.setdefault("DJANGO_SECRET_KEY", "solo-para-pruebas")

from .settings import *  # noqa: F403

SECRET_KEY = "solo-para-pruebas"  # noqa: S105
DEBUG = False
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_CLASSES": []}  # noqa: F405
ALLOWED_HOSTS = ["testserver", "localhost"]
