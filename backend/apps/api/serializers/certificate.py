"""Certificate and CertificateRevocation serializers."""
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.persistence.models import Certificate, CertificateRevocation


class CertificateReadSerializer(serializers.ModelSerializer):
    certificate_type_id = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    token = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            "id",
            "certificate_type_id",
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
    def get_status(self, obj):
        return "revoked" if hasattr(obj, "revocation") else "issued"

    @extend_schema_field(serializers.CharField)
    def get_token(self, obj):
        return obj.verification_token.token


class CertificateRevocationReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateRevocation
        fields = ["id", "certificate_id", "reason", "revoked_at", "revoked_by"]
