"""Configuración de Celery.

El worker permanece dormido durante las fases 1-4 (emisión sincrónica).
Se activa en fase 2 con `--profile celery`.
"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("cert")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
