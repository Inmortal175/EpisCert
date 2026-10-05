"""CertificateType views (RF-01, RF-02)."""
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.api.serializers.certificate_type import (
    CertificateTypeReadSerializer,
    CertificateTypeWriteSerializer,
    FieldDefinitionReadSerializer,
    FieldDefinitionWriteSerializer,
)
from apps.persistence.models import CertificateType


class CertificateTypeViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        queryset = CertificateType.objects.all().order_by("name")
        active = self.request.query_params.get("active")
        if active is not None:
            queryset = queryset.filter(active=active.lower() in ("1", "true", "yes"))
        return queryset

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return CertificateTypeReadSerializer
        return CertificateTypeWriteSerializer

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.active = False
        instance.save(update_fields=["active"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="fields")
    def fields(self, request, pk=None):
        certificate_type = self.get_object()
        if request.method == "GET":
            queryset = certificate_type.field_definitions.all().order_by("key")
            serializer = FieldDefinitionReadSerializer(queryset, many=True)
            return Response(serializer.data)

        serializer = FieldDefinitionWriteSerializer(
            data=request.data, context={"certificate_type": certificate_type}
        )
        serializer.is_valid(raise_exception=True)
        field_definition = serializer.save()
        return Response(
            FieldDefinitionReadSerializer(field_definition).data,
            status=status.HTTP_201_CREATED,
        )
