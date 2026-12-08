"""Configuración de Celery.

Las tareas viven en `apps/infrastructure/celery/tasks.py` (emisión de lotes
grandes, ADR-026). El worker arranca siempre con `make up` / `make prod-up`.
"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("cert")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
