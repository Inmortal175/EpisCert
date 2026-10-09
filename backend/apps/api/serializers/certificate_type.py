"""CertificateType and FieldDefinition serializers."""
from rest_framework import serializers

from apps.domain.exceptions import DomainError
from apps.persistence.models import CertificateType, FieldDefinition


class CertificateTypeWriteSerializer(serializers.ModelSerializer):
    """`code` es autogenerado server-side (ADR-019); no se acepta del cliente."""

    class Meta:
        model = CertificateType
        fields = ["name", "description", "active"]


class CertificateTypeReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateType
        fields = [
            "id",
            "code",
            "name",
            "description",
            "active",
            "created_at",
            "updated_at",
        ]


class FieldDefinitionWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = FieldDefinition
        fields = ["key", "label", "source", "source_path", "data_type", "required"]

    def validate_key(self, value):
        certificate_type = self.context["certificate_type"]
        queryset = FieldDefinition.objects.filter(
            certificate_type=certificate_type, key=value
        )
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise DomainError("duplicate_field_key")
        return value

    def create(self, validated_data):
        return FieldDefinition.objects.create(
            certificate_type=self.context["certificate_type"], **validated_data
        )

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class FieldDefinitionReadSerializer(serializers.ModelSerializer):
    certificate_type_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = FieldDefinition
        fields = [
            "id",
            "certificate_type_id",
            "key",
            "label",
            "source",
            "source_path",
            "data_type",
            "required",
        ]
