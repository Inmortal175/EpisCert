from django.core.exceptions import ValidationError
from django.db import models

from apps.domain.exceptions import DomainError
from apps.domain.validation import PlacementValidator

from .base import RatioField, UUIDModel
from .field_definition import FieldDefinition
from .template_version import TemplateVersion

_validator = PlacementValidator()


class PlacementBoundsMixin(models.Model):
    """Coordenadas relativas (0-1) sobre el lienzo de la página (INV-03, ADR-002)."""

    page = models.PositiveIntegerField(default=1)
    x_ratio = RatioField(max_digits=6, decimal_places=5)
    y_ratio = RatioField(max_digits=6, decimal_places=5)
    w_ratio = RatioField(max_digits=6, decimal_places=5)
    h_ratio = RatioField(max_digits=6, decimal_places=5)
    z_index = models.IntegerField(default=0)
    rotation = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    class Meta:
        abstract = True

    def clean(self) -> None:
        super().clean()
        error = _validator.bounds_error(self)
        if error is not None:
            raise ValidationError({"__all__": error})


class FieldPlacement(PlacementBoundsMixin, UUIDModel):
    """Posición de un FieldDefinition sobre una TemplateVersion (INV-03, INV-09)."""

    template_version = models.ForeignKey(
        TemplateVersion,
        on_delete=models.CASCADE,
        related_name="field_placements",
    )
    field_definition = models.ForeignKey(
        FieldDefinition,
        on_delete=models.CASCADE,
        related_name="placements",
    )

    class Meta:
        db_table = "field_placement"
        verbose_name = "Colocación de campo"
        verbose_name_plural = "Colocaciones de campo"
        ordering = ["template_version_id", "z_index", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["template_version", "field_definition"],
                name="uq_field_placement_version_field",
            ),
            models.CheckConstraint(
                condition=models.Q(x_ratio__gte=0) & models.Q(x_ratio__lte=1),
                name="ck_field_placement_ratio_x",
            ),
            models.CheckConstraint(
                condition=models.Q(y_ratio__gte=0) & models.Q(y_ratio__lte=1),
                name="ck_field_placement_ratio_y",
            ),
            models.CheckConstraint(
                condition=models.Q(w_ratio__gt=0) & models.Q(w_ratio__lte=1),
                name="ck_field_placement_ratio_w",
            ),
            models.CheckConstraint(
                condition=models.Q(h_ratio__gt=0) & models.Q(h_ratio__lte=1),
                name="ck_field_placement_ratio_h",
            ),
            models.CheckConstraint(
                condition=models.Q(x_ratio__lte=1 - models.F("w_ratio")),
                name="ck_field_placement_exceeds_canvas_x",
            ),
            models.CheckConstraint(
                condition=models.Q(y_ratio__lte=1 - models.F("h_ratio")),
                name="ck_field_placement_exceeds_canvas_y",
            ),
            models.CheckConstraint(
                condition=models.Q(page__gte=1),
                name="ck_field_placement_page",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.template_version_id}:{self.field_definition_id}"

    def save(self, *args, **kwargs):
        _validator.validate_bounds(self)
        _validator.validate_coherence(self)
        self._assert_parent_editable()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        self._assert_parent_editable()
        return super().delete(*args, **kwargs)

    def _assert_parent_editable(self) -> None:
        if self.template_version_id and not self.template_version.is_editable():
            raise DomainError("immutable_after_publish")
