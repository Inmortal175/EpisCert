"""Enrollment and PersonEnrollment serializers (RF-03, RF-04)."""
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.persistence.models import CertificateType, Enrollment, PersonEnrollment


class EnrollmentWriteSerializer(serializers.ModelSerializer):
    certificate_type_id = serializers.PrimaryKeyRelatedField(
        queryset=CertificateType.objects.all(), source="certificate_type"
    )

    class Meta:
        model = Enrollment
        fields = ["certificate_type_id", "name", "issue_date"]


class EnrollmentReadSerializer(serializers.ModelSerializer):
    counts = serializers.SerializerMethodField()

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "certificate_type_id",
            "name",
            "issue_date",
            "status",
            "created_at",
            "counts",
        ]

    @extend_schema_field(serializers.DictField)
    def get_counts(self, obj):
        person_enrollments = obj.person_enrollments
        return {
            "total": person_enrollments.count(),
            "pending": person_enrollments.filter(status="pending").count(),
            "issued": person_enrollments.filter(status="issued").count(),
            "error": person_enrollments.filter(status="error").count(),
            "skipped": person_enrollments.filter(status="skipped").count(),
        }


class PersonEnrollmentReadSerializer(serializers.ModelSerializer):
    """Public-safe view: never exposes dni, full_name, email or row_data."""

    class Meta:
        model = PersonEnrollment
        fields = ["id", "person_id", "source_row", "status", "error_message"]
