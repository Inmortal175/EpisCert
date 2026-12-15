"""Enrollment views (RF-03, RF-04, RF-05, RF-09)."""
import csv
import io
import json
import uuid
from dataclasses import asdict

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.api.serializers.enrollment import (
    EnrollmentReadSerializer,
    EnrollmentUpdateSerializer,
    EnrollmentWriteSerializer,
    ParticipantWriteSerializer,
    PersonEnrollmentReadSerializer,
    PersonEnrollmentUpdateSerializer,
)
from apps.application.email_sending import EmailSendingService
from apps.application.enrollment import EnrollmentService
from apps.application.enrollment.participant_service import ParticipantService
from apps.application.excel_ingestion import ExcelIngestionService
from apps.application.issuance import IssuanceService
from apps.application.signing.service import IssuanceOrderService
from apps.persistence.models import Enrollment, EnrollmentBatch


class SendEmailsRequestSerializer(serializers.Serializer):
    force = serializers.BooleanField(required=False, default=False)


class EmailBatchResultSerializer(serializers.Serializer):
    sent = serializers.IntegerField()
    skipped = serializers.IntegerField()
    errors = serializers.IntegerField()
    deferred = serializers.IntegerField()
    skipped_reasons = serializers.ListField(child=serializers.CharField())
    error_details = serializers.ListField(child=serializers.DictField())
    limit_window = serializers.CharField(allow_blank=True)
    retry_after = serializers.IntegerField()


_RATE_LIMIT_DETAIL = {
    "day": "Se alcanzó el límite diario de envío de correos.",
    "minute": "Se alcanzó el límite por minuto de envío de correos.",
}


def _void_orders(request, enrollment_id, reason: str) -> None:
    """RN-26.9: cambiar los participantes anula la orden de emisión vigente."""
    IssuanceOrderService().void_live_orders(
        enrollment_id, reason, actor=getattr(request.user, "username", "") or ""
    )


class EnrollmentViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "patch", "head", "options"]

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
        if self.action == "partial_update":
            return EnrollmentUpdateSerializer
        return EnrollmentWriteSerializer

    @extend_schema(
        request=EnrollmentUpdateSerializer, responses={200: EnrollmentReadSerializer}
    )
    def partial_update(self, request, *args, **kwargs):
        serializer = EnrollmentUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        enrollment = EnrollmentService().update(
            kwargs.get("pk"),
            name=serializer.validated_data.get("name"),
            issue_date=serializer.validated_data.get("issue_date"),
        )
        return Response(EnrollmentReadSerializer(enrollment).data)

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
        if report.ok_rows:
            _void_orders(request, enrollment.id, "Se cargaron participantes desde un Excel.")
        errors_csv_url = None
        if report.error_rows or report.skipped_rows:
            errors_csv_url = (
                f"/api/v1/enrollments/{enrollment.id}"
                f"/batches/{report.batch_id}/errors.csv"
            )
        return Response(
            {
                "batch_id": str(report.batch_id),
                "total_rows": report.total_rows,
                "ok_rows": report.ok_rows,
                "error_rows": report.error_rows,
                "skipped_rows": report.skipped_rows,
                "errors_csv_url": errors_csv_url,
                "email_changes": [asdict(change) for change in report.email_changes],
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @extend_schema(
        parameters=[
            OpenApiParameter("batch_id", OpenApiTypes.UUID, OpenApiParameter.PATH)
        ],
        responses={200: OpenApiTypes.STR},
    )
    @action(
        detail=True,
        methods=["get"],
        url_path=r"batches/(?P<batch_id>[^/.]+)/errors\.csv",
    )
    def errors_csv(self, request, pk=None, batch_id=None):
        enrollment = self.get_object()
        try:
            uuid.UUID(str(batch_id))
        except (ValueError, TypeError) as exc:
            raise NotFound("batch_not_found") from exc
        batch = get_object_or_404(EnrollmentBatch, id=batch_id)
        rows = (
            enrollment.person_enrollments.filter(batch=batch)
            .exclude(status="pending")
            .select_related("person")
            .order_by("source_row")
        )
        if not enrollment.person_enrollments.filter(batch=batch).exists():
            raise NotFound("batch_not_found")

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            ["source_row", "status", "error_message", "dni", "full_name", "email"]
        )
        for row in rows:
            person = row.person
            row_data = row.row_data or {}
            writer.writerow(
                [
                    row.source_row,
                    row.status,
                    row.error_message,
                    person.dni if person else row_data.get("dni", ""),
                    person.full_name if person else row_data.get("full_name", ""),
                    person.email if person else row_data.get("email", ""),
                ]
            )
        response = HttpResponse(
            buffer.getvalue().encode("utf-8-sig"),
            content_type="text/csv; charset=utf-8",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="errores-ingesta-{batch_id}.csv"'
        )
        return response

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"], url_path=r"template\.xlsx")
    def template(self, request, pk=None):
        enrollment = self.get_object()
        data = ExcelIngestionService().build_template(enrollment)
        response = HttpResponse(
            data,
            content_type=(
                "application/vnd.openxmlformats-officedocument"
                ".spreadsheetml.sheet"
            ),
        )
        response["Content-Disposition"] = (
            f'attachment; filename="plantilla-participantes-{enrollment.id}.xlsx"'
        )
        return response

    @extend_schema(
        request=ParticipantWriteSerializer,
        responses={201: PersonEnrollmentReadSerializer},
    )
    @action(detail=True, methods=["post"], url_path="participants")
    def participants(self, request, pk=None):
        serializer = ParticipantWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        person_enrollment = ParticipantService().add(
            pk, serializer.validated_data["values"]
        )
        _void_orders(request, pk, "Se agregó un participante a la promoción.")
        return Response(
            PersonEnrollmentReadSerializer(person_enrollment).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="mark-ready")
    def mark_ready(self, request, pk=None):
        enrollment = EnrollmentService().mark_ready(pk)
        return Response(EnrollmentReadSerializer(enrollment).data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "dni",
                OpenApiTypes.STR,
                description="Filtra por coincidencia parcial del DNI (RN-03.8).",
            )
        ]
    )
    @action(detail=True, methods=["get"], url_path="person-enrollments")
    def person_enrollments(self, request, pk=None):
        enrollment = self.get_object()
        queryset = (
            enrollment.person_enrollments.select_related("person").order_by(
                "source_row"
            )
        )
        status_param = request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)
        dni = request.query_params.get("dni", "").strip()
        if dni:
            queryset = queryset.filter(person__dni__contains=dni)
        page = self.paginate_queryset(queryset)
        serializer = PersonEnrollmentReadSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "person_enrollment_id",
                OpenApiTypes.UUID,
                OpenApiParameter.PATH,
                description="ID de la inscripción de persona.",
            )
        ],
        request=PersonEnrollmentUpdateSerializer,
        responses={200: PersonEnrollmentReadSerializer},
    )
    @action(
        detail=True,
        methods=["patch"],
        url_path=r"person-enrollments/(?P<person_enrollment_id>[^/.]+)",
    )
    def person_enrollment_detail(
        self, request, pk=None, person_enrollment_id=None
    ):
        serializer = PersonEnrollmentUpdateSerializer(
            data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        person_enrollment = ParticipantService().update_row_data(
            pk, person_enrollment_id, serializer.validated_data.get("row_data", {})
        )
        _void_orders(request, pk, "Se modificaron los datos de un participante.")
        return Response(PersonEnrollmentReadSerializer(person_enrollment).data)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "person_enrollment_id",
                OpenApiTypes.UUID,
                OpenApiParameter.PATH,
                description="ID de la inscripción de persona.",
            )
        ],
        responses={200: PersonEnrollmentReadSerializer},
    )
    @action(
        detail=True,
        methods=["post"],
        url_path=r"person-enrollments/(?P<person_enrollment_id>[^/.]+)/retry",
    )
    def retry_person_enrollment(
        self, request, pk=None, person_enrollment_id=None
    ):
        person_enrollment = ParticipantService().retry(pk, person_enrollment_id)
        _void_orders(request, pk, "Se reintentó un participante de la promoción.")
        return Response(PersonEnrollmentReadSerializer(person_enrollment).data)

    @action(detail=True, methods=["post"], url_path="issue")
    def issue(self, request, pk=None):
        # RN-09.12: small batches issue inline (200); large ones are handed to
        # the worker (202) and their progress is read from GET /enrollments/{id}.
        outcome = IssuanceService().request_issue(pk)
        if outcome.mode == "async":
            return Response(
                {
                    "enrollment_id": str(outcome.enrollment_id),
                    "status": "issuing",
                    "mode": "async",
                    "total": outcome.total,
                },
                status=status.HTTP_202_ACCEPTED,
                headers={"Location": request.path.rsplit("/issue", 1)[0]},
            )
        result = outcome.batch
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
        body = SendEmailsRequestSerializer(data=request.data or {})
        body.is_valid(raise_exception=True)
        result = EmailSendingService().send_batch(enrollment, force=body.validated_data["force"])
        payload = EmailBatchResultSerializer(result).data
        if result.deferred > 0:
            # RN-22.7: exceso de cuota -> 429 con Retry-After calculado por la ventana agotada.
            # El cuerpo conserva lo enviado.
            return Response(
                {
                    "type": "about:blank",
                    "title": "Límite de envío alcanzado",
                    "status": 429,
                    "code": "email_rate_limited",
                    "detail": _RATE_LIMIT_DETAIL[result.limit_window],
                    **payload,
                },
                status=429,
                headers={"Retry-After": str(result.retry_after)},
                content_type="application/problem+json",
            )
        return Response(payload)
