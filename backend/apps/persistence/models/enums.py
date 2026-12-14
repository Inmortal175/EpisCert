from django.db import models


class FieldSource(models.TextChoices):
    PERSON = "person", "Persona"
    ENROLLMENT = "enrollment", "Inscripción"
    SYSTEM = "system", "Sistema"
    LITERAL = "literal", "Literal"


class FieldDataType(models.TextChoices):
    TEXT = "text", "Texto"
    NUMBER = "number", "Número"
    DATE = "date", "Fecha"
    BOOL = "bool", "Booleano"


class EnrollmentStatus(models.TextChoices):
    DRAFT = "draft", "Borrador"
    READY = "ready", "Lista"
    ISSUING = "issuing", "Emitiendo"
    ISSUED = "issued", "Emitida"
    ARCHIVED = "archived", "Archivada"


class PersonEnrollmentStatus(models.TextChoices):
    PENDING = "pending", "Pendiente"
    ISSUED = "issued", "Emitida"
    ERROR = "error", "Error"
    SKIPPED = "skipped", "Omitida"


class AssetKind(models.TextChoices):
    SIGNATURE = "signature", "Firma"
    SEAL = "seal", "Sello"
    LOGO = "logo", "Logo"
    QR = "qr", "QR"


class Align(models.TextChoices):
    LEFT = "left", "Izquierda"
    CENTER = "center", "Centro"
    RIGHT = "right", "Derecha"
    JUSTIFY = "justify", "Justificado"


class VAlign(models.TextChoices):
    TOP = "top", "Arriba"
    MIDDLE = "middle", "Medio"
    BOTTOM = "bottom", "Abajo"


class Overflow(models.TextChoices):
    CLIP = "clip", "Recortar"
    SHRINK = "shrink", "Reducir"
    WRAP = "wrap", "Ajustar"


class SignedAtSource(models.TextChoices):
    """Origen de la hora de una firma (RN-26.26)."""

    SYSTEM = "system", "Hora de importación del sistema"
    TSA = "tsa", "Sello de tiempo"


class RevocationMethod(models.TextChoices):
    """Cómo se comprobó la revocación del certificado del firmante (RN-26.27)."""

    OCSP = "ocsp", "OCSP"
    CRL = "crl", "CRL"
    NONE = "none", "No comprobada (tolerada y auditada)"
