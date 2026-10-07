from decimal import Decimal

from django.db import models

from apps.domain.ids import new_id


class RatioField(models.DecimalField):
    """DecimalField for 0-1 ratios that accepts floats without binary noise.

    Django converts a float to Decimal using the binary representation
    (0.1 -> 0.1000000000000000055...), which breaks ``full_clean()`` for a
    field with a fixed number of decimal places. Converting through
    ``str()`` keeps the intended value (0.1 -> Decimal("0.1")).
    """

    def to_python(self, value):
        if isinstance(value, float):
            return Decimal(str(value))
        return super().to_python(value)


class UUIDModel(models.Model):
    """Primary key UUID v7 (time-ordered, no secuencial en claro) — RNF-38."""

    id = models.UUIDField(primary_key=True, default=new_id, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
