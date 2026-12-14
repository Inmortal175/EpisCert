"""Actualiza la confianza para validar firmas de órdenes (RF-26, RN-26.24, RN-26.27).

Descarga la TSL oficial de INDECOPI, la verifica (firma anclada y vigencia) y solo entonces
reemplaza la copia local; descarga también las CRL configuradas. Pensado para correr de forma
periódica (cron o tarea programada). Si algo falla, conserva la copia anterior y termina con error.
"""
import hashlib
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

from asn1crypto import crl as asn1_crl
from asn1crypto import pem
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.domain.exceptions import DomainError
from apps.infrastructure.signing.trust_list import TrustListCache, fetch_with_retry


class Command(BaseCommand):
    help = "Descarga y verifica la TSL de INDECOPI y las CRL configuradas (RN-26.24, RN-26.27)."

    def handle(self, *args, **options):
        if not settings.SIGNING_TSL_URL or not settings.SIGNING_TSL_SIGNER_CERT:
            raise CommandError(
                "Configura SIGNING_TSL_URL y SIGNING_TSL_SIGNER_CERT para usar la TSL oficial."
            )
        signer = Path(settings.SIGNING_TSL_SIGNER_CERT)
        if not signer.is_file():
            raise CommandError("No existe el certificado del emisor de la TSL.")
        try:
            count = TrustListCache(settings.SIGNING_TSL_PATH).refresh(
                settings.SIGNING_TSL_URL,
                signer_cert_der=signer.read_bytes(),
                now=datetime.now(UTC),
                fetch=lambda url: fetch_with_retry(url),
            )
        except DomainError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f"TSL actualizada: {count} autoridades de certificación.")

        stored = self._refresh_crls()
        self.stdout.write(f"CRL actualizadas: {stored}.")

    def _refresh_crls(self) -> int:
        urls = [u.strip() for u in settings.SIGNING_CRL_URLS.split(",") if u.strip()]
        target = Path(settings.SIGNING_CRL_DIR)
        stored = failed = 0
        for url in urls:
            try:
                data = fetch_with_retry(url)
                body = pem.unarmor(data)[2] if pem.detect(data) else data
                asn1_crl.CertificateList.load(body).native  # noqa: B018 - valida que se lea
            except (DomainError, ValueError, TypeError, KeyError) as exc:
                failed += 1
                self.stderr.write(f"CRL no actualizada ({urlparse(url).netloc}): {exc}")
                continue
            target.mkdir(parents=True, exist_ok=True)
            name = hashlib.sha256(url.encode()).hexdigest()[:16] + ".crl"
            temp = target / (name + ".tmp")
            temp.write_bytes(body)
            temp.replace(target / name)
            stored += 1
        if failed:
            raise CommandError(f"{failed} CRL no se pudieron actualizar (se conservan las anteriores).")
        return stored
