"""Firmantes, órdenes de emisión firmadas y requisito de orden (RF-26, RN-26.11..RN-26.14)."""
from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api.pdf_download import pdf_download_response
from apps.application.signing.service import MAX_SIGNED_PDF_BYTES, IssuanceOrderService
from apps.domain.exceptions import DomainError

TAG = "signing"


def _service() -> IssuanceOrderService:
    return IssuanceOrderService(
        tolerate_unknown_revocation=settings.SIGNING_TOLERATE_UNKNOWN_REVOCATION
    )


def _actor(request) -> str:
    return getattr(request.user, "username", "") or ""


class SignerSerializer(serializers.Serializer):
    dni = serializers.CharField(max_length=8)
    full_name = serializers.CharField(max_length=200)
    active = serializers.BooleanField(read_only=True)


class SignerCreateSerializer(serializers.Serializer):
    dni = serializers.CharField(max_length=20)
    full_name = serializers.CharField(max_length=200)
    certificate_fingerprint = serializers.CharField(max_length=64, required=False, allow_blank=True)


def _signer_payload(signer) -> dict:
    return {"dni": signer.dni, "full_name": signer.full_name, "active": signer.active}


class SignerListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=[TAG], responses={200: SignerSerializer(many=True)})
    def get(self, request):
        return Response([_signer_payload(s) for s in _service().list_signers()])

    @extend_schema(tags=[TAG], request=SignerCreateSerializer, responses={201: SignerSerializer})
    def post(self, request):
        data = SignerCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        signer = _service().register_signer(actor=_actor(request), **data.validated_data)
        return Response(_signer_payload(signer), status=status.HTTP_201_CREATED)


class SignerDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=[TAG], responses={204: None})
    def delete(self, request, dni):
        _service().remove_signer(dni, actor=_actor(request))
        return Response(status=status.HTTP_204_NO_CONTENT)


class SlotRequestSerializer(serializers.Serializer):
    role = serializers.CharField(max_length=100, allow_blank=True, required=False, default="")
    designated_dni = serializers.CharField(
        max_length=20, allow_blank=True, allow_null=True, required=False, default=None
    )


class OrderCreateSerializer(serializers.Serializer):
    enrollment_id = serializers.UUIDField()
    slots = SlotRequestSerializer(many=True, allow_empty=False)


class OrderSignatureSerializer(serializers.Serializer):
    signer_dni = serializers.CharField()
    signer_name = serializers.CharField()
    signed_at = serializers.DateTimeField()
    signed_at_source = serializers.CharField()
    revocation_method = serializers.CharField()


class OrderSlotSerializer(serializers.Serializer):
    number = serializers.IntegerField()
    role = serializers.CharField()
    designated_dni = serializers.CharField(allow_null=True)
    designated_name = serializers.CharField()
    signature = OrderSignatureSerializer(allow_null=True)


class OrderSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    code = serializers.CharField()
    enrollment_id = serializers.UUIDField()
    state = serializers.ChoiceField(choices=["awaiting_signatures", "authorized", "void"])
    participants_count = serializers.IntegerField()
    required_signatures = serializers.IntegerField()
    signed = serializers.IntegerField()
    missing_slots = serializers.ListField(child=serializers.IntegerField())
    data_root = serializers.CharField()
    created_at = serializers.DateTimeField()
    voided_at = serializers.DateTimeField(allow_null=True)
    void_reason = serializers.CharField(allow_blank=True)
    slots = OrderSlotSerializer(many=True)


class SignatureUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class VoidSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=True)


class OrderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=[TAG],
        parameters=[OpenApiParameter("enrollment_id", OpenApiTypes.UUID, required=False)],
        responses={200: OrderSerializer(many=True)},
    )
    def get(self, request):
        enrollment_id = request.query_params.get("enrollment_id") or None
        return Response(_service().list_orders(enrollment_id))

    @extend_schema(tags=[TAG], request=OrderCreateSerializer, responses={201: OrderSerializer})
    def post(self, request):
        data = OrderCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        service = _service()
        order = service.create_order(
            data.validated_data["enrollment_id"],
            data.validated_data["slots"],
            actor=_actor(request),
        )
        return Response(service.describe(order.id), status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=[TAG], responses={200: OrderSerializer})
    def get(self, request, order_id):
        return Response(_service().describe(order_id))


class OrderPdfView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=[TAG], responses={(200, "application/pdf"): OpenApiTypes.BINARY})
    def get(self, request, order_id):
        code, uri, sha = _service().download(order_id)
        return pdf_download_response(
            request, pdf_uri=uri, pdf_sha256=sha, filename=f"orden-{code}.pdf"
        )


class OrderSignatureUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    @extend_schema(
        tags=[TAG],
        request={"multipart/form-data": SignatureUploadSerializer},
        responses={200: OrderSerializer},
    )
    def post(self, request, order_id):
        upload = SignatureUploadSerializer(data=request.data)
        upload.is_valid(raise_exception=True)
        file = upload.validated_data["file"]
        if file.size > MAX_SIGNED_PDF_BYTES:
            raise DomainError("signed_pdf_too_large")
        service = _service()
        service.import_signature(order_id, file.read(), actor=_actor(request))
        return Response(service.describe(order_id))


class OrderVoidView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=[TAG], request=VoidSerializer, responses={200: OrderSerializer})
    def post(self, request, order_id):
        data = VoidSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        service = _service()
        service.void(order_id, data.validated_data["reason"], actor=_actor(request))
        return Response(service.describe(order_id))


class SigningSettingsSerializer(serializers.Serializer):
    signed_order_required = serializers.BooleanField()


class SigningSettingsView(APIView):
    """GET/PUT /signing-settings: exige o no una orden firmada para emitir (RN-26.1, RN-26.2)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(tags=[TAG], responses={200: SigningSettingsSerializer})
    def get(self, request):
        return Response({"signed_order_required": _service().signed_order_required()})

    @extend_schema(
        tags=[TAG], request=SigningSettingsSerializer, responses={200: SigningSettingsSerializer}
    )
    def put(self, request):
        data = SigningSettingsSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        value = _service().set_signed_order_required(
            data.validated_data["signed_order_required"], actor=_actor(request)
        )
        return Response({"signed_order_required": value})
