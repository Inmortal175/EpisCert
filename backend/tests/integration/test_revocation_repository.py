"""Integration tests for revocation race handling (RF-13, RN-13.1).

The service checks `exists_for_certificate` before inserting, but two
concurrent requests can both pass that check. The `OneToOneField` is the real
guard; the persistence adapter must translate its `IntegrityError` into the
domain error `already_revoked` (not a 500).
"""
from datetime import UTC, datetime

import pytest

from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError
from tests.integration._public_factories import make_certificate

pytestmark = [pytest.mark.django_db, pytest.mark.rf("RF-13")]


def test_revocation_repository_translates_unique_violation() -> None:
    certificate, _ = make_certificate()
    repository = get_repository("certificate_revocation")

    repository.create(
        certificate=certificate,
        reason="Primera revocación",
        revoked_at=datetime(2026, 1, 2, tzinfo=UTC),
    )

    with pytest.raises(DomainError, match="already_revoked"):
        repository.create(
            certificate=certificate,
            reason="Perdió la carrera",
            revoked_at=datetime(2026, 1, 2, tzinfo=UTC),
        )
