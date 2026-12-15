from django.db import models

from ..constraints import CharsetLength
from .base import TimeStampedModel, UUIDModel
from .enrollment import Enrollment
from .enums import RevocationMethod, SignedAtSource
from .signer import Signer
from .template_version import TemplateVersion


class IssuanceOrder(UUIDModel, TimeStampedModel):
    """Orden de emisión que firman de 1 a 4 personas con su DNIe (RF-26, INV-15).

    Los campos comprometidos (raíz, sal, cantidad, PDF inicial) son inmutables por trigger.
    El estado es derivado: anulada si `voided_at` existe; en espera o autorizada según la
    cantidad de firmas frente a `required_signatures` (no se almacena).
    """

    enrollment = models.ForeignKey(
        Enrollment, on_delete=models.PROTECT, related_name="issuance_orders"
    )
    template_version = models.ForeignKey(
        TemplateVersion, on_delete=models.PROTECT, related_name="issuance_orders"
    )
    template_version_sha256 = models.CharField(max_length=64)
    code = models.CharField(max_length=30, unique=True)
    participants_count = models.PositiveIntegerField()
    data_root = models.CharField(max_length=64)
    order_salt = models.CharField(max_length=64)
    required_signatures = models.PositiveSmallIntegerField()
    pdf_uri = models.CharField(max_length=500)
    pdf_sha256 = models.CharField(max_length=64)
    voided_at = models.DateTimeField(null=True, blank=True)
    void_reason = models.TextField(blank=True, default="")

    class Meta:
        db_table = "issuance_order"
        verbose_name = "Orden de emisión"
        verbose_name_plural = "Órdenes de emisión"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(required_signatures__gte=1, required_signatures__lte=4),
                name="ck_issuance_order_required_signatures",
            ),
            models.CheckConstraint(
                condition=models.Q(participants_count__gte=1),
                name="ck_issuance_order_participants",
            ),
            models.CheckConstraint(
                condition=CharsetLength("data_root", chars="0-9a-f", min_length=64),
                name="ck_issuance_order_data_root",
            ),
            # La sal tiene al menos 16 bytes (32 caracteres hex): RN-26.4.
            models.CheckConstraint(
                condition=CharsetLength(
                    "order_salt", chars="0-9a-f", min_length=32, max_length=64
                ),
                name="ck_issuance_order_salt",
            ),
        ]

    def __str__(self) -> str:
        return self.code


class OrderSlot(UUIDModel):
    """Espacio de firma de una orden: posición, cargo y firmante designado (RN-26.17)."""

    order = models.ForeignKey(IssuanceOrder, on_delete=models.PROTECT, related_name="slots")
    number = models.PositiveSmallIntegerField()
    role = models.CharField(max_length=100, blank=True, default="")
    designated_signer = models.ForeignKey(
        Signer, null=True, blank=True, on_delete=models.PROTECT, related_name="designated_slots"
    )

    class Meta:
        db_table = "order_slot"
        verbose_name = "Espacio de firma"
        verbose_name_plural = "Espacios de firma"
        ordering = ["order_id", "number"]
        constraints = [
            models.UniqueConstraint(fields=["order", "number"], name="uq_order_slot_number"),
            models.CheckConstraint(
                condition=models.Q(number__gte=1, number__lte=4),
                name="ck_order_slot_number",
            ),
        ]


class OrderSignature(UUIDModel):
    """Firma importada y verificada de un espacio; solo se inserta (INV-15)."""

    order = models.ForeignKey(IssuanceOrder, on_delete=models.PROTECT, related_name="signatures")
    slot = models.OneToOneField(OrderSlot, on_delete=models.PROTECT, related_name="signature")
    signer = models.ForeignKey(Signer, on_delete=models.PROTECT, related_name="signatures")
    pdf_uri = models.CharField(max_length=500)
    pdf_sha256 = models.CharField(max_length=64)
    certificate_serial = models.CharField(max_length=80)
    certificate_fingerprint = models.CharField(max_length=64)
    signed_at = models.DateTimeField()
    signed_at_source = models.CharField(max_length=10, choices=SignedAtSource.choices)
    revocation_checked_at = models.DateTimeField()
    revocation_method = models.CharField(max_length=10, choices=RevocationMethod.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "order_signature"
        verbose_name = "Firma de orden"
        verbose_name_plural = "Firmas de orden"
        ordering = ["order_id", "slot__number"]
        constraints = [
            models.UniqueConstraint(fields=["order", "signer"], name="uq_order_signature_signer"),
            models.CheckConstraint(
                condition=models.Q(signed_at_source__in=["system", "tsa"]),
                name="ck_order_signature_source",
            ),
            models.CheckConstraint(
                condition=models.Q(revocation_method__in=["ocsp", "crl", "none"]),
                name="ck_order_signature_revocation",
            ),
        ]


class OrderLeaf(UUIDModel):
    """Hoja comprometida de la orden, una por participante; solo se inserta (INV-15).

    Permite verificar cada fila al emitir sin depender del resto: si los datos de un
    participante cambiaron, solo su hoja deja de coincidir (RN-26.10).
    """

    order = models.ForeignKey(IssuanceOrder, on_delete=models.PROTECT, related_name="leaves")
    person_enrollment = models.ForeignKey(
        "PersonEnrollment", on_delete=models.PROTECT, related_name="order_leaves"
    )
    leaf_index = models.PositiveIntegerField()
    leaf_hash = models.CharField(max_length=64)

    class Meta:
        db_table = "order_leaf"
        verbose_name = "Hoja de orden"
        verbose_name_plural = "Hojas de orden"
        ordering = ["order_id", "leaf_index"]
        constraints = [
            models.UniqueConstraint(fields=["order", "leaf_index"], name="uq_order_leaf_index"),
            models.UniqueConstraint(
                fields=["order", "person_enrollment"], name="uq_order_leaf_participant"
            ),
            models.CheckConstraint(
                condition=CharsetLength("leaf_hash", chars="0-9a-f", min_length=64),
                name="ck_order_leaf_hash",
            ),
        ]
