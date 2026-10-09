from decimal import Decimal

from django.db import models

from apps.domain.exceptions import DomainError

from .base import UUIDModel
from .enums import Align, Overflow, VAlign
from .field_placement import FieldPlacement


class ParagraphFormat(UUIDModel):
    """Formato de presentación del texto de un FieldPlacement (RF-07)."""

    field_placement = models.OneToOneField(
        FieldPlacement,
        on_delete=models.CASCADE,
        related_name="paragraph_format",
    )
    align = models.CharField(max_length=10, choices=Align.choices, default=Align.LEFT)
    valign = models.CharField(max_length=10, choices=VAlign.choices, default=VAlign.TOP)
    font_family = models.CharField(max_length=100, default="Helvetica")
    font_size_pt = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("12.00")
    )
    color_hex = models.CharField(max_length=7, default="#000000")
    line_height = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("1.20")
    )
    overflow = models.CharField(
        max_length=10, choices=Overflow.choices, default=Overflow.SHRINK
    )
    uppercase = models.BooleanField(default=False)
    bold = models.BooleanField(default=False)
    italic = models.BooleanField(default=False)
    underline = models.BooleanField(default=False)
    prefix = models.CharField(max_length=50, blank=True, default="")
    suffix = models.CharField(max_length=50, blank=True, default="")
    date_format = models.CharField(max_length=30, default="dd/MM/yyyy")

    class Meta:
        db_table = "paragraph_format"
        verbose_name = "Formato de párrafo"
        verbose_name_plural = "Formatos de párrafo"

    def __str__(self) -> str:
        return f"format({self.field_placement_id})"

    def _assert_parent_editable(self) -> None:
        if self.field_placement_id:
            placement = self.field_placement
            if not placement.template_version.is_editable():
                raise DomainError("immutable_after_publish")

    def save(self, *args, **kwargs):
        self._assert_parent_editable()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        self._assert_parent_editable()
        return super().delete(*args, **kwargs)
