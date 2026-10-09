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


class EnrollmentUpdateSerializer(serializers.Serializer):
    """Editable fields of an Enrollment (name always; issue_date pre-issuance)."""

    name = serializers.CharField(max_length=255, required=False)
    issue_date = serializers.DateField(required=False, allow_null=True)


class EnrollmentReadSerializer(serializers.ModelSerializer):
    counts = serializers.SerializerMethodField()
    certificate_type_name = serializers.SerializerMethodField()

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "certificate_type_id",
            "certificate_type_name",
            "name",
            "issue_date",
            "status",
            "created_at",
            "counts",
        ]

    @extend_schema_field(serializers.CharField)
    def get_certificate_type_name(self, obj):
        return obj.certificate_type.name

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
    """Admin view: includes the holder's name/DNI/email for readability."""

    full_name = serializers.SerializerMethodField()
    dni = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()

    class Meta:
        model = PersonEnrollment
        fields = [
            "id",
            "person_id",
            "source_row",
            "status",
            "error_message",
            "full_name",
            "dni",
            "email",
            "row_data",
        ]

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_full_name(self, obj):
        return obj.person.full_name if obj.person else None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_dni(self, obj):
        return obj.person.dni if obj.person else None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_email(self, obj):
        return obj.person.email if obj.person else None


class ParticipantWriteSerializer(serializers.Serializer):
    """Individual participant: field key → value (RF-03, US-01)."""

    values = serializers.DictField()


class PersonEnrollmentUpdateSerializer(serializers.Serializer):
    """Editable enrollment-specific values of a participant."""

    row_data = serializers.DictField(required=False)
