"""Certificate and CertificateRevocation serializers."""
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.persistence.models import Certificate, CertificateRevocation


class CertificateReadSerializer(serializers.ModelSerializer):
    certificate_type_id = serializers.SerializerMethodField()
    certificate_type_name = serializers.SerializerMethodField()
    certificate_code = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    token = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            "id",
            "certificate_type_id",
            "certificate_type_name",
            "certificate_code",
            "full_name",
            "template_version_id",
            "issued_at",
            "expires_at",
            "status",
            "token",
            "pdf_sha256",
        ]

    @extend_schema_field(serializers.UUIDField)
    def get_certificate_type_id(self, obj):
        return str(obj.template_version.template.certificate_type_id)

    @extend_schema_field(serializers.CharField)
    def get_certificate_type_name(self, obj):
        return obj.template_version.template.certificate_type.name

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_certificate_code(self, obj):
        snapshot = obj.data_snapshot or {}
        return (snapshot.get("system_fields") or {}).get("certificate_code")

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_full_name(self, obj):
        person = obj.person_enrollment.person
        return person.full_name if person else None

    @extend_schema_field(serializers.CharField)
    def get_status(self, obj):
        return "revoked" if hasattr(obj, "revocation") else "issued"

    @extend_schema_field(serializers.CharField)
    def get_token(self, obj):
        return obj.verification_token.token


class CertificateRevocationReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateRevocation
        fields = ["id", "certificate_id", "reason", "revoked_at", "revoked_by"]
