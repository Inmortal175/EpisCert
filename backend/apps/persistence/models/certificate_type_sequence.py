from django.db import models


class CertificateTypeSequence(models.Model):
    """Secuencia anual de códigos `CT-{YYYY}-{NNNN}` (ADR-019, INV-11).

    `year` es la PK; `last_value` es el último número usado ese año.
    El reinicio anual es natural: al no existir la fila del año nuevo,
    se crea con `last_value=0`.
    """

    year = models.IntegerField(primary_key=True)
    last_value = models.IntegerField(default=0)

    class Meta:
        db_table = "certificate_type_sequence"
        verbose_name = "Secuencia de tipos de certificado"
        verbose_name_plural = "Secuencias de tipos de certificado"

    def __str__(self) -> str:
        return f"{self.year}:{self.last_value}"
