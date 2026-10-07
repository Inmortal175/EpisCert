"""EmailSettings singleton + cifrado — RF-22, RNF-40, INV-12, ADR-021.

Tests rojos (FASE B): `EmailSettings` y `get_fernet` aún no existen.

Seam de cifrado asumido (convención estilo Django User):
- `EmailSettings.set_password(raw)` cifra en `password_encrypted`.
- `EmailSettings.password` (property) descifra.
"""
import pytest
from cryptography.fernet import Fernet, InvalidToken
from django.db import IntegrityError, transaction
from django.test import override_settings

from apps.infrastructure.crypto.fernet import get_fernet
from apps.persistence.models import EmailSettings

pytestmark = pytest.mark.django_db


def _fields():
    return {
        "host": "smtp.gmail.com",
        "port": 587,
        "username": "sender@example.com",
        "from_name": "Certificados",
        "from_email": "sender@example.com",
        "use_tls": True,
    }


def test_email_settings_singleton():
    EmailSettings.objects.create(id=1, **_fields())

    assert EmailSettings.objects.count() == 1

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            EmailSettings.objects.create(id=2, **_fields())

    assert EmailSettings.objects.count() == 1


def test_email_settings_password_encrypted():
    settings = EmailSettings(**_fields())
    settings.set_password("my-secret")
    settings.save()

    assert settings.password_encrypted != "my-secret"

    settings.refresh_from_db()
    assert settings.password == "my-secret"


def test_email_settings_rotation():
    key1 = Fernet.generate_key().decode()
    key2 = Fernet.generate_key().decode()

    with override_settings(FERNET_KEYS=[key1]):
        token = get_fernet().encrypt(b"secret")

    with override_settings(FERNET_KEYS=[key2, key1]):
        multifernet = get_fernet()
        # Descifra con key2 (falla) y cae a key1.
        assert multifernet.decrypt(token) == b"secret"
        # Re-cifra con la clave primaria (key2).
        reencrypted = multifernet.encrypt(b"secret")

    with override_settings(FERNET_KEYS=[key2]):
        assert get_fernet().decrypt(reencrypted) == b"secret"

    with override_settings(FERNET_KEYS=[key1]):
        with pytest.raises(InvalidToken):
            get_fernet().decrypt(reencrypted)
