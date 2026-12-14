from apps.persistence.models import Certificate


class DjangoCertificateRepository:
    """Certificate repository backed by the Django ORM."""

    def get(self, certificate_id):
        return Certificate.objects.filter(id=certificate_id).first()

    def get_by_person_enrollment(self, person_enrollment_id):
        return Certificate.objects.filter(
            person_enrollment_id=person_enrollment_id
        ).first()

    def list_for_enrollment(self, enrollment_id):
        return list(
            Certificate.objects.filter(
                person_enrollment__enrollment_id=enrollment_id
            )
            .select_related(
                "person_enrollment__person",
                "verification_token",
                "revocation",
            )
            .order_by("person_enrollment__source_row")
        )

    def list_by_person_dni(self, dni: str):
        return list(
            Certificate.objects.filter(person_enrollment__person__dni=dni)
            .select_related(
                "person_enrollment__person",
                "template_version__template__certificate_type",
                "verification_token",
                "revocation",
            )
            .order_by("-issued_at")
        )

    def create(
        self,
        *,
        person_enrollment,
        template_version,
        data_snapshot: dict,
        pdf_uri: str,
        pdf_sha256: str,
        issued_at,
        order_id=None,
        order_leaf_index: int | None = None,
        order_proof: list[str] | None = None,
    ) -> Certificate:
        return Certificate.objects.create(
            person_enrollment=person_enrollment,
            template_version=template_version,
            data_snapshot=data_snapshot,
            pdf_uri=pdf_uri,
            pdf_sha256=pdf_sha256,
            issued_at=issued_at,
            order_id=order_id,
            order_leaf_index=order_leaf_index,
            order_proof=order_proof,
        )
