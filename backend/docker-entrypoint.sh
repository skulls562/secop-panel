#!/bin/sh
# Migra la base y, si SEED_ON_START=1, carga la semilla reproducible antes de servir.
set -e
python manage.py migrate --noinput
if [ "${SEED_ON_START:-0}" = "1" ]; then
  python manage.py cargar_semilla
fi
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers "${WEB_CONCURRENCY:-3}" --access-logfile -
