"""Repositorio de identidad institucional (RF-25). Lee y guarda el singleton."""
from apps.domain.institution.identity import InstitutionIdentity
from apps.persistence.models import InstitutionSettings


class DjangoInstitutionSettingsRepository:
    def get(self) -> InstitutionIdentity:
        row = InstitutionSettings.objects.filter(id=1).first()
        if row is None:
            return InstitutionIdentity()
        return InstitutionIdentity(
            entity_name=row.entity_name,
            pdf_author=row.pdf_author,
            certificate_email_subject=row.certificate_email_subject,
            certificate_email_body=row.certificate_email_body,
            contact_email=row.contact_email,
            contact_phone=row.contact_phone,
            website=row.website,
            address=row.address,
        )

    def save(self, identity: InstitutionIdentity) -> InstitutionIdentity:
        InstitutionSettings.objects.update_or_create(
            id=1,
            defaults={
                "entity_name": identity.entity_name,
                "pdf_author": identity.pdf_author,
                "certificate_email_subject": identity.certificate_email_subject,
                "certificate_email_body": identity.certificate_email_body,
                "contact_email": identity.contact_email,
                "contact_phone": identity.contact_phone,
                "website": identity.website,
                "address": identity.address,
            },
        )
        return identity

    def signed_order_required(self) -> bool:
        """RN-26.1: si la emisión exige una orden de emisión autorizada."""
        row = InstitutionSettings.objects.filter(id=1).first()
        return bool(row and row.signed_order_required)

    def set_signed_order_required(self, value: bool) -> None:
        InstitutionSettings.objects.update_or_create(
            id=1, defaults={"signed_order_required": bool(value)}
        )
