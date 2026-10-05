from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from apps.domain.exceptions import DomainError

from .base import RatioField, UUIDModel
from .field_definition import FieldDefinition
from .template_version import TemplateVersion


class PlacementBoundsMixin(models.Model):
    """Coordenadas relativas (0-1) sobre el lienzo de la página (INV-03, ADR-002)."""

    page = models.PositiveIntegerField(default=1)
    x_ratio = RatioField(max_digits=6, decimal_places=5)
    y_ratio = RatioField(max_digits=6, decimal_places=5)
    w_ratio = RatioField(max_digits=6, decimal_places=5)
    h_ratio = RatioField(max_digits=6, decimal_places=5)
    z_index = models.IntegerField(default=0)

    class Meta:
        abstract = True

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        for name in ("x_ratio", "y_ratio", "w_ratio", "h_ratio"):
            value = getattr(self, name)
            if value is None:
                continue
            if name in ("w_ratio", "h_ratio"):
                out_of_bounds = value <= 0 or value > 1
            else:
                out_of_bounds = value < 0 or value > 1
            if out_of_bounds:
                errors[name] = "ratio_out_of_bounds"
        if not errors and (
            self.x_ratio + self.w_ratio > Decimal("1")
            or self.y_ratio + self.h_ratio > Decimal("1")
        ):
            errors["__all__"] = "placement_exceeds_canvas"
        if errors:
            raise ValidationError(errors)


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
        self._assert_coherence()
        self._assert_parent_editable()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        self._assert_parent_editable()
        return super().delete(*args, **kwargs)

    def _assert_coherence(self) -> None:
        if not (self.field_definition_id and self.template_version_id):
            return
        field_type_id = self.field_definition.certificate_type_id
        template_type_id = self.template_version.template.certificate_type_id
        if field_type_id != template_type_id:
            raise DomainError("field_definition_wrong_type")

    def _assert_parent_editable(self) -> None:
        if self.template_version_id and not self.template_version.is_editable():
            raise DomainError("immutable_after_publish")
