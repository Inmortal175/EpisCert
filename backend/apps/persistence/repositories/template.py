from apps.persistence.models import Template


class DjangoTemplateRepository:
    """Template repository backed by the Django ORM."""

    def get(self, template_id):
        return (
            Template.objects.select_related("certificate_type")
            .filter(id=template_id)
            .first()
        )

    def create(self, *, certificate_type_id, name, active=True) -> Template:
        return Template.objects.create(
            certificate_type_id=certificate_type_id, name=name, active=active
        )

    def list(self) -> list[Template]:
        return list(Template.objects.select_related("certificate_type").order_by("name"))
