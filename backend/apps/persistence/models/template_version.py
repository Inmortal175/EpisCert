from django.db import models
from django.utils import timezone

from apps.domain.exceptions import DomainError

from .base import UUIDModel
from .template import Template


class TemplateVersion(UUIDModel):
    """Versión inmutable de una plantilla una vez publicada (INV-01, ADR-007)."""

    template = models.ForeignKey(
        Template,
        on_delete=models.CASCADE,
        related_name="versions",
    )
    version = models.PositiveIntegerField()
    pdf_uri = models.CharField(max_length=500)
    pdf_sha256 = models.CharField(max_length=64)
    page_count = models.PositiveIntegerField(default=1)
    width_pt = models.DecimalField(max_digits=10, decimal_places=4)
    height_pt = models.DecimalField(max_digits=10, decimal_places=4)
    pdf_presigned = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "template_version"
        verbose_name = "Versión de plantilla"
        verbose_name_plural = "Versiones de plantilla"
        ordering = ["template_id", "version"]
        constraints = [
            models.UniqueConstraint(
                fields=["template", "version"],
                name="uq_template_version_template_number",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.template_id} v{self.version}"

    def is_editable(self) -> bool:
        return self.published_at is None

    def _assert_editable(self) -> None:
        if not self.is_editable():
            raise DomainError("immutable_after_publish")

    def publish(self) -> None:
        if self.published_at is not None:
            raise DomainError("version_already_published")
        # La validación de >=1 FieldPlacement (RN-08.1, US-03) vive en
        # `TemplateVersionService.publish()`, el punto de entrada de la
        # aplicación. Este método es de bajo nivel y no la repite.
        self.published_at = timezone.now()
        self.save(update_fields=["published_at"])
