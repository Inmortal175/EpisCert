from apps.persistence.models import FieldDefinition


class DjangoFieldDefinitionRepository:
    """FieldDefinition repository backed by the Django ORM."""

    def list_for_certificate_type(self, certificate_type_id) -> list[FieldDefinition]:
        return list(
            FieldDefinition.objects.filter(
                certificate_type_id=certificate_type_id
            ).order_by("key")
        )

    def list_required(self, certificate_type_id) -> list[FieldDefinition]:
        return list(
            FieldDefinition.objects.filter(
                certificate_type_id=certificate_type_id,
                required=True,
            ).order_by("key")
        )
