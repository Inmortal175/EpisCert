"""Person serializers (RF-03): admin can correct a holder's data."""
from rest_framework import serializers

from apps.persistence.models import Person


class PersonWriteSerializer(serializers.Serializer):
    """Editable fields of a Person (INV-05 uniqueness checked in the service)."""

    full_name = serializers.CharField(max_length=255, required=False)
    dni = serializers.CharField(max_length=20, required=False)
    email = serializers.EmailField(
        max_length=255, required=False, allow_blank=True
    )


class PersonReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Person
        fields = ["id", "dni", "full_name", "email"]
