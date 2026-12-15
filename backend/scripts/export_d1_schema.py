"""Genera el SQL que deja una base D1 lista (T-293): esquema, datos de Django y administrador.

Uso (en el contenedor `backend`): ADMIN_PASSWORD=... python scripts/export_d1_schema.py <salida.sql>
El archivo trae el hash de la contraseña del administrador: no se sube al repositorio.
"""
import os
import sqlite3
import sys
import tempfile

DATABASE = os.path.join(tempfile.mkdtemp(), "schema.sqlite3")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.test_sqlite"

import django  # noqa: E402
from django.conf import settings  # noqa: E402

settings.DATABASES["default"]["NAME"] = DATABASE
# La caché del despliegue en Cloudflare es una tabla (CACHE_BACKEND=database): se crea aquí.
settings.CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}
# La configuración de pruebas usa MD5 para ir rápido: el administrador lleva el hasher real.
settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.PBKDF2PasswordHasher"]
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.core.management import call_command  # noqa: E402


def statements():
    connection = sqlite3.connect(DATABASE)
    kinds = {
        kind: [
            row[0]
            for row in connection.execute(
                "SELECT sql FROM sqlite_master WHERE type = ? AND sql IS NOT NULL "
                "AND name NOT LIKE 'sqlite_%' ORDER BY rootpage, name",
                [kind],
            )
        ]
        for kind in ("table", "index", "trigger")
    }
    data = [
        line.rstrip(";")
        for line in connection.iterdump()
        if line.startswith("INSERT INTO") and not line.startswith('INSERT INTO "sqlite_')
    ]
    connection.close()
    # Los datos antes que los triggers: los triggers protegen filas que ya existen.
    return [*kinds["table"], *kinds["index"], "PRAGMA defer_foreign_keys = true", *data, *kinds["trigger"]]


call_command("migrate", verbosity=0)
call_command("createcachetable", verbosity=0)
password = os.environ.get("ADMIN_PASSWORD", "")
if password:
    user = os.environ.get("ADMIN_USERNAME", "admin")
    get_user_model().objects.create_superuser(
        username=user, email=os.environ.get("ADMIN_EMAIL", ""), password=password
    )
with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as output:
    for statement in statements():
        output.write(statement.rstrip(";") + ";\n")
