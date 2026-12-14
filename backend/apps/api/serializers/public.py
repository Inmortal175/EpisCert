"""Whitelisted serializers for public verification (RF-11, RF-12).

These serializers are the contract boundary for `/public/*`: they only
expose the explicitly declared fields, never the underlying model and
never PII (RN-20.5, RNF-06).
"""
from rest_framework import serializers


class CertificateSummarySerializer(serializers.Serializer):
    certificate_type_name = serializers.CharField()
    certificate_code = serializers.CharField()
    issued_at = serializers.DateTimeField()
    status = serializers.CharField()
    token = serializers.CharField()


class OrderSignerSerializer(serializers.Serializer):
    name = serializers.CharField()
    role = serializers.CharField()
    signed_at = serializers.DateTimeField(allow_null=True)


class SignedOrderSerializer(serializers.Serializer):
    code = serializers.CharField()
    required_signatures = serializers.IntegerField()
    signed = serializers.IntegerField()
    signers = OrderSignerSerializer(many=True)
    proof_valid = serializers.BooleanField()
    signed_pdf_available = serializers.BooleanField()


class CertificateViewSerializer(serializers.Serializer):
    certificate_type_name = serializers.CharField()
    issued_at = serializers.DateTimeField()
    status = serializers.CharField()
    revoked_at = serializers.DateTimeField(allow_null=True)
    revocation_reason = serializers.CharField(allow_null=True)
    order = SignedOrderSerializer(allow_null=True)


class CertificateListSerializer(serializers.Serializer):
    certificates = CertificateSummarySerializer(many=True)
