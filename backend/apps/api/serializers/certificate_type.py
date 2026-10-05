"""CertificateType and FieldDefinition serializers."""
from rest_framework import serializers

from apps.domain.exceptions import DomainError
from apps.persistence.models import CertificateType, FieldDefinition


class CertificateTypeWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateType
        fields = ["code", "name", "description", "active"]
        extra_kwargs = {"code": {"validators": []}}

    def validate_code(self, value):
        queryset = CertificateType.objects.filter(code=value)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise DomainError("duplicate_code")
        return value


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
        if FieldDefinition.objects.filter(
            certificate_type=certificate_type, key=value
        ).exists():
            raise DomainError("duplicate_field_key")
        return value

    def create(self, validated_data):
        return FieldDefinition.objects.create(
            certificate_type=self.context["certificate_type"], **validated_data
        )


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
