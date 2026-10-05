from django.db import models

from .base import TimeStampedModel, UUIDModel


class Person(UUIDModel, TimeStampedModel):
    """Identidad única de una persona física, identificada por DNI (INV-05)."""

    dni = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=255)
    email = models.EmailField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "person"
        verbose_name = "Persona"
        verbose_name_plural = "Personas"
        ordering = ["full_name"]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.dni})"
