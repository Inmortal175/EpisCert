"""Factories for public verification integration tests."""
from datetime import UTC, datetime

from apps.persistence.models import (
    Certificate,
    CertificateRevocation,
    CertificateType,
    Enrollment,
    Person,
    PersonEnrollment,
    Template,
    TemplateVersion,
    VerificationToken,
)

DEFAULT_ISSUED_AT = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def make_person(dni: str = "12345678", full_name: str = "Juan Pérez") -> Person:
    return Person.objects.create(dni=dni, full_name=full_name)


def add_certificate(
    person: Person,
    *,
    name: str = "Curso Python",
    token: str = "opaque-token-1",
    revoked: bool = False,
    expires_at=None,
    issued_at=None,
):
    certificate_type = CertificateType.objects.create(code=f"C-{token}", name=name)
    template = Template.objects.create(certificate_type=certificate_type, name=name)
    version = TemplateVersion.objects.create(
        template=template,
        version=1,
        pdf_uri="s3://x.pdf",
        pdf_sha256="0" * 64,
        page_count=1,
        width_pt=595.0,
        height_pt=842.0,
        pdf_presigned=False,
    )
    enrollment = Enrollment.objects.create(
        certificate_type=certificate_type, name="Promo"
    )
    person_enrollment = PersonEnrollment.objects.create(
        enrollment=enrollment,
        person=person,
        source_row=1,
        status="issued",
        row_data={"nota": "18"},
    )
    certificate = Certificate.objects.create(
        person_enrollment=person_enrollment,
        template_version=version,
        data_snapshot={
            "template_version_id": str(version.id),
            "field_keys": ["nota"],
            "system_fields": {
                "issue_date": "2026-01-01",
                "certificate_code": f"CERT-{token}",
            },
            "values": {"dni": person.dni},
        },
        pdf_uri="s3://cert.pdf",
        pdf_sha256="1" * 64,
        issued_at=issued_at or DEFAULT_ISSUED_AT,
    )
    verification_token = VerificationToken.objects.create(
        certificate=certificate,
        token=token,
        expires_at=expires_at,
    )
    if revoked:
        CertificateRevocation.objects.create(
            certificate=certificate,
            reason="Error en los datos",
            revoked_at=datetime(2026, 1, 2, 12, 0, tzinfo=UTC),
        )
    return certificate, verification_token


def make_certificate(**kwargs):
    """Create a Person with a single Certificate and return (certificate, token)."""
    person = make_person(dni=kwargs.pop("dni", "12345678"))
    return add_certificate(person, **kwargs)
