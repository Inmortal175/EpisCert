"""Conexión SMTP con timeout (hipótesis F de la corrección de envío, RN-22.10)."""
from unittest import mock

import pytest
from django.test import override_settings

from apps.infrastructure.email.smtp import build_smtp_connection
from apps.persistence.models import EmailSettings


@pytest.mark.rnf("RNF-39")
@override_settings(EMAIL_TIMEOUT=15)
def test_build_smtp_connection_sets_timeout():
    settings_obj = EmailSettings(host="smtp.gmail.com", port=587, username="u", from_email="u@x.com")
    with mock.patch("apps.infrastructure.email.smtp.get_connection") as connection:
        build_smtp_connection(settings_obj)

    assert connection.call_args.kwargs["timeout"] == 15
