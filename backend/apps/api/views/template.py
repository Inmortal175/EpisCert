"""Template and TemplateVersion views (RF-06, RF-08)."""
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.api.serializers.template import (
    FieldPlacementReadSerializer,
    FieldPlacementWriteSerializer,
    ImagePlacementReadSerializer,
    ImagePlacementWriteSerializer,
    TemplateReadSerializer,
    TemplateVersionReadSerializer,
    TemplateWriteSerializer,
)
from apps.application.template_version import TemplateVersionService
from apps.domain.exceptions import DomainError
from apps.persistence.models import Template, TemplateVersion


class TemplateViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        queryset = Template.objects.select_related("certificate_type").order_by("name")
        if self.action == "list":
            certificate_type_id = self.request.query_params.get("certificate_type_id")
            if certificate_type_id:
                queryset = queryset.filter(certificate_type_id=certificate_type_id)
        return queryset

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return TemplateReadSerializer
        return TemplateWriteSerializer

    def create(self, request, *args, **kwargs):
        serializer = TemplateWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        template = serializer.save()
        return Response(
            TemplateReadSerializer(template).data, status=status.HTTP_201_CREATED
        )

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="versions",
        parser_classes=[MultiPartParser, FormParser],
    )
    def versions(self, request, pk=None):
        template = self.get_object()
        if request.method == "GET":
            serializer = TemplateVersionReadSerializer(
                template.versions.all().order_by("-version"), many=True
            )
            return Response(serializer.data)

        pdf = request.FILES.get("pdf")
        if pdf is None:
            raise ValidationError({"pdf": ["Este campo es obligatorio."]})
        pdf_presigned = str(request.data.get("pdf_presigned", "false")).lower() in (
            "1",
            "true",
            "yes",
        )
        version = TemplateVersionService().create_version(
            template.id, pdf.read(), pdf_presigned
        )
        return Response(
            TemplateVersionReadSerializer(version).data, status=status.HTTP_201_CREATED
        )


class TemplateVersionViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        return TemplateVersion.objects.select_related("template").order_by(
            "-created_at"
        )

    def get_serializer_class(self):
        return TemplateVersionReadSerializer

    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed("POST")

    def update(self, request, *args, **kwargs):
        raise MethodNotAllowed("PUT")

    def partial_update(self, request, *args, **kwargs):
        raise MethodNotAllowed("PATCH")

    def destroy(self, request, *args, **kwargs):
        template_version = self.get_object()
        if template_version.published_at is not None:
            raise DomainError("immutable_after_publish")
        template_version.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="placements")
    def placements(self, request, pk=None):
        template_version = self.get_object()
        if request.method == "GET":
            return Response(
                {
                    "field_placements": FieldPlacementReadSerializer(
                        template_version.field_placements.all(), many=True
                    ).data,
                    "image_placements": ImagePlacementReadSerializer(
                        template_version.image_placements.all(), many=True
                    ).data,
                }
            )

        kind = request.data.get("kind")
        if kind == "field":
            write_serializer = FieldPlacementWriteSerializer
            read_serializer = FieldPlacementReadSerializer
        elif kind == "image":
            write_serializer = ImagePlacementWriteSerializer
            read_serializer = ImagePlacementReadSerializer
        else:
            raise ValidationError({"kind": ["Debe ser 'field' o 'image'."]})

        serializer = write_serializer(
            data=request.data, context={"template_version": template_version}
        )
        serializer.is_valid(raise_exception=True)
        placement = serializer.save()
        return Response(read_serializer(placement).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="publish")
    def publish(self, request, pk=None):
        template_version = TemplateVersionService().publish(pk)
        return Response(TemplateVersionReadSerializer(template_version).data)

    @action(detail=True, methods=["post"], url_path="preview")
    def preview(self, request, pk=None):
        pdf_bytes = TemplateVersionService().preview(
            pk, request.data.get("sample_data", {})
        )
        return HttpResponse(pdf_bytes, content_type="application/pdf")
