"""Template and TemplateVersion views (RF-06, RF-08)."""
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed, NotFound, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.api.serializers.template import (
    FieldPlacementReadSerializer,
    FieldPlacementWriteSerializer,
    ImagePlacementReadSerializer,
    ImagePlacementWriteSerializer,
    ParagraphFormatSerializer,
    TemplateReadSerializer,
    TemplateUpdateSerializer,
    TemplateVersionReadSerializer,
    TemplateWriteSerializer,
)
from apps.application.registry import get_repository
from apps.application.signing.service import IssuanceOrderService
from apps.application.template_version import TemplateVersionService
from apps.domain.exceptions import DomainError
from apps.persistence.models import (
    FieldPlacement,
    ParagraphFormat,
    Template,
    TemplateVersion,
)


class TemplateViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "patch", "head", "options"]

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
        if self.action == "partial_update":
            return TemplateUpdateSerializer
        return TemplateWriteSerializer

    def partial_update(self, request, *args, **kwargs):
        template = self.get_object()
        serializer = TemplateUpdateSerializer(
            template, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(TemplateReadSerializer(template).data)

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
                template.versions.select_related(
                    "template__certificate_type"
                ).order_by("-version"),
                many=True,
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
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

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

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "placement_id",
                OpenApiTypes.UUID,
                OpenApiParameter.PATH,
                description="ID del placement (field o image).",
            )
        ]
    )
    @action(
        detail=True,
        methods=["patch", "delete"],
        url_path=r"placements/(?P<placement_id>[^/.]+)",
    )
    def placement_detail(self, request, pk=None, placement_id=None):
        template_version = self.get_object()
        placement = self._find_placement(template_version, placement_id)
        if placement is None:
            raise NotFound("Placement no encontrado.")

        if request.method.lower() == "delete":
            placement.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        payload = dict(request.data)
        paragraph_data = payload.pop("paragraph_format", None)

        if isinstance(placement, FieldPlacement):
            write_serializer = FieldPlacementWriteSerializer
            read_serializer = FieldPlacementReadSerializer
        else:
            write_serializer = ImagePlacementWriteSerializer
            read_serializer = ImagePlacementReadSerializer

        serializer = write_serializer(
            placement,
            data=payload,
            partial=True,
            context={"template_version": template_version},
        )
        serializer.is_valid(raise_exception=True)
        placement = serializer.save()

        if paragraph_data is not None and isinstance(placement, FieldPlacement):
            format_object = getattr(placement, "paragraph_format", None)
            if format_object is None:
                format_object = ParagraphFormat.objects.create(
                    field_placement=placement
                )
            format_serializer = ParagraphFormatSerializer(
                format_object, data=paragraph_data, partial=True
            )
            format_serializer.is_valid(raise_exception=True)
            format_serializer.save()

        return Response(read_serializer(placement).data)

    @staticmethod
    def _find_placement(template_version, placement_id):
        field_placement = template_version.field_placements.filter(
            id=placement_id
        ).first()
        if field_placement is not None:
            return field_placement
        return template_version.image_placements.filter(id=placement_id).first()

    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        template_version = self.get_object()
        storage = get_repository("storage")
        if not storage.exists(template_version.pdf_uri):
            raise NotFound("PDF no encontrado.")
        data = storage.get(template_version.pdf_uri)
        response = HttpResponse(data, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'inline; filename="{template_version.id}.pdf"'
        )
        response["Cache-Control"] = "private, max-age=0"
        return response

    @staticmethod
    def _void_orders(request, template_version, reason: str) -> None:
        """RN-26.9: cambiar la plantilla vigente anula las órdenes que firmaron la anterior."""
        IssuanceOrderService().void_live_orders_for_certificate_type(
            template_version.template.certificate_type_id,
            reason,
            actor=getattr(request.user, "username", "") or "",
        )

    @action(detail=True, methods=["post"], url_path="publish")
    def publish(self, request, pk=None):
        template_version = TemplateVersionService().publish(pk)
        self._void_orders(request, template_version, "Se publicó una nueva versión de la plantilla.")
        return Response(TemplateVersionReadSerializer(template_version).data)

    @action(detail=True, methods=["post"], url_path="activate")
    def activate(self, request, pk=None):
        template_version = TemplateVersionService().activate(pk)
        self._void_orders(request, template_version, "Se cambió la versión vigente de la plantilla.")
        return Response(TemplateVersionReadSerializer(template_version).data)

    @action(detail=True, methods=["post"], url_path="preview")
    def preview(self, request, pk=None):
        pdf_bytes = TemplateVersionService().preview(
            pk, request.data.get("sample_data", {})
        )
        return HttpResponse(pdf_bytes, content_type="application/pdf")
