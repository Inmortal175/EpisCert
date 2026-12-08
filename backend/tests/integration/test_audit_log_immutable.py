"""INV-14: la base de datos impide alterar la auditoría."""
import pytest
from django.db import DatabaseError, transaction

from apps.persistence.models import AuditLog

pytestmark = pytest.mark.django_db


def _entry() -> AuditLog:
    return AuditLog.objects.create(entity_type="Person", action="created")


@pytest.mark.inv("INV-14")
def test_update_audit_log_is_rejected_by_database():
    entry = _entry()

    with pytest.raises(DatabaseError, match="audit_log_immutable"), transaction.atomic():
        AuditLog.objects.filter(id=entry.id).update(action="altered")


@pytest.mark.inv("INV-14")
def test_delete_audit_log_is_rejected_by_database():
    entry = _entry()

    with pytest.raises(DatabaseError, match="audit_log_immutable"), transaction.atomic():
        AuditLog.objects.filter(id=entry.id).delete()
