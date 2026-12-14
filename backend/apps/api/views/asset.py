"""Asset views (RF-06, T-096/T-098)."""
import hashlib
import logging

from django.http import HttpResponse
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.api.serializers.asset import AssetReadSerializer, AssetWriteSerializer
from apps.application.registry import get_repository
from apps.domain.qr.generator import QrGenerator
from apps.persistence.models import Asset

logger = logging.getLogger(__name__)


class AssetViewSet(viewsets.GenericViewSet):
    http_method_names = ["get", "post", "head", "options"]
    serializer_class = AssetReadSerializer

    def get_serializer_class(self):
        if self.action == "create":
            return AssetWriteSerializer
        return AssetReadSerializer

    def get_queryset(self):
        queryset = Asset.objects.all().order_by("-created_at")
        kind = self.request.query_params.get("kind")
        if kind:
            queryset = queryset.filter(kind=kind)
        return queryset

    def list(self, request, *args, **kwargs):
        serializer = AssetReadSerializer(self.get_queryset(), many=True)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        asset = self.get_object()
        return Response(AssetReadSerializer(asset).data)

    def create(self, request, *args, **kwargs):
        serializer = AssetWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        asset = serializer.save()
        return Response(
            AssetReadSerializer(asset).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(
        request=None,
        responses={201: AssetReadSerializer, 200: AssetReadSerializer},
    )
    @action(detail=False, methods=["post"], url_path="qr")
    def qr(self, request):
        """Return the singleton QR placeholder asset (idempotent)."""
        existing = Asset.objects.filter(kind="qr").first()
        if existing is not None:
            return Response(AssetReadSerializer(existing).data)
        png = QrGenerator().generate("https://example.invalid/verify")
        sha256 = hashlib.sha256(png).hexdigest()
        uri = get_repository("storage").save(png, f"assets/qr/{sha256}.png")
        asset = Asset.objects.create(
            kind="qr", uri=uri, sha256=sha256, mime="image/png"
        )
        return Response(
            AssetReadSerializer(asset).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    @action(
        detail=True,
        methods=["get"],
        url_path="content",
        parser_classes=[MultiPartParser, FormParser],
    )
    def content(self, request, pk=None):
        asset = self.get_object()
        try:
            data = get_repository("storage").get(asset.uri)
        except FileNotFoundError as exc:
            logger.warning("El archivo del asset %s no existe en el almacenamiento", asset.id)
            raise NotFound("El archivo del recurso no está disponible.") from exc
        response = HttpResponse(data, content_type=asset.mime)
        response["Content-Disposition"] = "inline"
        response["Cache-Control"] = "private, max-age=31536000, immutable"
        return response
