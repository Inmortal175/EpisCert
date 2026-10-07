"""Reset anual de la secuencia de `code` — RF-01, INV-11, ADR-019.

Test rojo (FASE B): `CertificateTypeService` y la tabla
`CertificateTypeSequence` aún no existen; `freezegun` no está instalado.
"""
import pytest
from freezegun import freeze_time

from apps.application.certificate_type import CertificateTypeService

pytestmark = pytest.mark.django_db


def test_certificate_type_code_sequence_resets_annually():
    service = CertificateTypeService()

    with freeze_time("2024-12-31"):
        first = service.create(name="Tipo 2024")

    with freeze_time("2025-01-01"):
        second = service.create(name="Tipo 2025")

    assert first.code == "CT-2024-0001"
    assert second.code == "CT-2025-0001"
