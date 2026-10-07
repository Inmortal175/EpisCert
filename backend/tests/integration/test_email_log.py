"""EmailLog inmutable y registrado — RNF-41, INV-10.

Tests rojos (FASE B): el trigger de inmutabilidad y el servicio de envío
no existen.

Nota: se espera `DatabaseError` (no `IntegrityError`) porque el trigger
`RAISE EXCEPTION` se mapea así en Django — consistente con
`test_db_enforcement.py`.
"""
from datetime import UTC, datetime

import pytest
from django.db import DatabaseError, connection

from apps.application.email_sending import EmailSendingService
from apps.persistence.models import EmailLog

from ._email_factories import (
    build_enrollment_with_certificates,
    configure_email_settings,
)

pytestmark = pytest.mark.django_db


def _raw(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])


def test_email_log_immutable():
    log = EmailLog.objects.create(
        email="a@example.com",
        status="sent",
        sent_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )

    with pytest.raises(DatabaseError):
        _raw(
            "UPDATE email_log SET status = 'error' WHERE id = %s",
            [str(log.id)],
        )

    with pytest.raises(DatabaseError):
        _raw("DELETE FROM email_log WHERE id = %s", [str(log.id)])


def test_email_log_recorded():
    configure_email_settings()
    enrollment, _ = build_enrollment_with_certificates(3)

    EmailSendingService().send_batch(enrollment)

    logs = EmailLog.objects.all()
    assert logs.count() == 3
    assert all(log.status == "sent" for log in logs)
    assert all(log.sent_at is not None for log in logs)
