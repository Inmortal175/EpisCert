from apps.persistence.models import Certificate


class DjangoCertificateRepository:
    """Certificate repository backed by the Django ORM."""

    def get(self, certificate_id):
        return Certificate.objects.filter(id=certificate_id).first()

    def get_by_person_enrollment(self, person_enrollment_id):
        return Certificate.objects.filter(
            person_enrollment_id=person_enrollment_id
        ).first()

    def create(
        self,
        *,
        person_enrollment,
        template_version,
        data_snapshot: dict,
        pdf_uri: str,
        pdf_sha256: str,
        issued_at,
    ) -> Certificate:
        return Certificate.objects.create(
            person_enrollment=person_enrollment,
            template_version=template_version,
            data_snapshot=data_snapshot,
            pdf_uri=pdf_uri,
            pdf_sha256=pdf_sha256,
            issued_at=issued_at,
        )
