"""Factories para tests de email (RF-22)."""
from datetime import UTC, datetime
from uuid import uuid4

from apps.infrastructure.storage.filesystem import LocalFilesystemStorage
from apps.persistence.models import (
    Certificate,
    CertificateType,
    EmailSettings,
    Enrollment,
    Person,
    PersonEnrollment,
    Template,
    TemplateVersion,
    VerificationToken,
)

ISSUED_AT = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def configure_email_settings() -> EmailSettings:
    settings_obj = EmailSettings(
        host="smtp.gmail.com",
        port=587,
        username="sender@example.com",
        from_name="Certificados",
        from_email="sender@example.com",
        use_tls=True,
    )
    settings_obj.set_password("app-password")
    settings_obj.save()
    return settings_obj


def build_enrollment_with_certificates(n: int, emails=None):
    """Crea un Enrollment `issued` con n certificados y sus tokens.

    `emails[i]` (o "" para simular falta de email). Si `emails=None`,
    todos reciben `p{i}@example.com`.
    """
    certificate_type = CertificateType.objects.create(code="PY", name="Python")
    template = Template.objects.create(
        certificate_type=certificate_type, name="Diploma"
    )
    version = TemplateVersion.objects.create(
        template=template,
        version=1,
        pdf_uri="s3://x",
        pdf_sha256="0" * 64,
        page_count=1,
        width_pt=595.0,
        height_pt=842.0,
        pdf_presigned=False,
    )
    enrollment = Enrollment.objects.create(
        certificate_type=certificate_type, name="Promo", status="issued"
    )

    certificates = []
    for index in range(n):
        email = emails[index] if emails is not None else f"p{index}@example.com"
        person = Person.objects.create(
            dni=f"1000000{index}",
            full_name=f"Persona {index}",
            email=email or "",
        )
        person_enrollment = PersonEnrollment.objects.create(
            enrollment=enrollment,
            person=person,
            source_row=index + 1,
            status="issued",
        )
        pdf_uri = LocalFilesystemStorage().save(
            b"%PDF-1.4 test", f"certificates/{uuid4()}.pdf"
        )
        certificate = Certificate.objects.create(
            person_enrollment=person_enrollment,
            template_version=version,
            data_snapshot={"values": {}},
            pdf_uri=pdf_uri,
            pdf_sha256="1" * 64,
            issued_at=ISSUED_AT,
        )
        VerificationToken.objects.create(
            certificate=certificate, token=f"token-{index}"
        )
        certificates.append(certificate)

    return enrollment, certificates
