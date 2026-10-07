"""Enrollment views (RF-03, RF-04, RF-05, RF-09)."""
import json

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.api.serializers.enrollment import (
    EnrollmentReadSerializer,
    EnrollmentWriteSerializer,
    PersonEnrollmentReadSerializer,
)
from apps.application.email_sending import EmailSendingService
from apps.application.enrollment import EnrollmentService
from apps.application.excel_ingestion import ExcelIngestionService
from apps.application.issuance import IssuanceService
from apps.persistence.models import Enrollment


class EnrollmentViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = Enrollment.objects.select_related("certificate_type").order_by(
            "-created_at"
        )
        if self.action == "list":
            certificate_type_id = self.request.query_params.get("certificate_type_id")
            if certificate_type_id:
                queryset = queryset.filter(certificate_type_id=certificate_type_id)
            status_param = self.request.query_params.get("status")
            if status_param:
                queryset = queryset.filter(status=status_param)
        return queryset

    def get_serializer_class(self):
        if self.action in ("list", "retrieve", "mark_ready"):
            return EnrollmentReadSerializer
        return EnrollmentWriteSerializer

    def create(self, request, *args, **kwargs):
        serializer = EnrollmentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save()
        return Response(
            EnrollmentReadSerializer(enrollment).data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="upload",
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload(self, request, pk=None):
        enrollment = self.get_object()
        upload_file = request.FILES.get("file")
        if upload_file is None:
            raise ValidationError({"file": ["Este campo es obligatorio."]})
        try:
            mapping = json.loads(request.data.get("mapping", "{}"))
        except json.JSONDecodeError as exc:
            raise ValidationError({"mapping": ["JSON inválido."]}) from exc

        report = ExcelIngestionService().ingest(
            enrollment=enrollment, file_bytes=upload_file.read(), mapping=mapping
        )
        return Response(
            {
                "batch_id": str(report.batch_id),
                "total_rows": report.total_rows,
                "ok_rows": report.ok_rows,
                "error_rows": report.error_rows,
                "skipped_rows": report.skipped_rows,
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=["post"], url_path="mark-ready")
    def mark_ready(self, request, pk=None):
        enrollment = EnrollmentService().mark_ready(pk)
        return Response(EnrollmentReadSerializer(enrollment).data)

    @action(detail=True, methods=["get"], url_path="person-enrollments")
    def person_enrollments(self, request, pk=None):
        enrollment = self.get_object()
        queryset = enrollment.person_enrollments.all().order_by("source_row")
        status_param = request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)
        page = self.paginate_queryset(queryset)
        serializer = PersonEnrollmentReadSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=["post"], url_path="issue")
    def issue(self, request, pk=None):
        result = IssuanceService().issue_batch(pk)
        return Response(
            {
                "enrollment_id": str(result.enrollment_id),
                "issued": result.issued,
                "errors": result.errors,
                "skipped": result.skipped,
                "error_details": result.error_details,
            }
        )

    @action(detail=True, methods=["post"], url_path="send-emails")
    def send_emails(self, request, pk=None):
        enrollment = self.get_object()
        force = bool(request.data.get("force", False))
        result = EmailSendingService().send_batch(enrollment, force=force)
        return Response(
            {
                "sent": result.sent,
                "skipped": result.skipped,
                "errors": result.errors,
                "error_details": result.error_details,
            }
        )
