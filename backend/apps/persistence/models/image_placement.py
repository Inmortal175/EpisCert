from django.db import models

from apps.domain.exceptions import DomainError

from .asset import Asset
from .base import UUIDModel
from .field_placement import PlacementBoundsMixin, _validator
from .template_version import TemplateVersion


class ImagePlacement(PlacementBoundsMixin, UUIDModel):
    """Posición de un Asset sobre una TemplateVersion (INV-03)."""

    template_version = models.ForeignKey(
        TemplateVersion,
        on_delete=models.CASCADE,
        related_name="image_placements",
    )
    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="placements",
    )
    only_if_presigned_false = models.BooleanField(default=False)

    class Meta:
        db_table = "image_placement"
        verbose_name = "Colocación de imagen"
        verbose_name_plural = "Colocaciones de imagen"
        ordering = ["template_version_id", "z_index", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(x_ratio__gte=0) & models.Q(x_ratio__lte=1),
                name="ck_image_placement_ratio_x",
            ),
            models.CheckConstraint(
                condition=models.Q(y_ratio__gte=0) & models.Q(y_ratio__lte=1),
                name="ck_image_placement_ratio_y",
            ),
            models.CheckConstraint(
                condition=models.Q(w_ratio__gt=0) & models.Q(w_ratio__lte=1),
                name="ck_image_placement_ratio_w",
            ),
            models.CheckConstraint(
                condition=models.Q(h_ratio__gt=0) & models.Q(h_ratio__lte=1),
                name="ck_image_placement_ratio_h",
            ),
            models.CheckConstraint(
                condition=models.Q(x_ratio__lte=1 - models.F("w_ratio")),
                name="ck_image_placement_exceeds_canvas_x",
            ),
            models.CheckConstraint(
                condition=models.Q(y_ratio__lte=1 - models.F("h_ratio")),
                name="ck_image_placement_exceeds_canvas_y",
            ),
            models.CheckConstraint(
                condition=models.Q(page__gte=1),
                name="ck_image_placement_page",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.template_version_id}:{self.asset_id}"

    def _assert_parent_editable(self) -> None:
        if self.template_version_id and not self.template_version.is_editable():
            raise DomainError("immutable_after_publish")

    def save(self, *args, **kwargs):
        _validator.validate_bounds(self)
        self._assert_parent_editable()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        self._assert_parent_editable()
        return super().delete(*args, **kwargs)
