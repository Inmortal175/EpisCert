"""Confianza y revocación del certificado del firmante con pyHanko (RF-26, RN-26.6, RN-26.27).

La cadena debe llegar a una raíz configurada. La revocación sale de las CRL/OCSP entregadas y,
si `allow_fetching`, de las URL del propio certificado (OCSP de RENIEC con respaldo CRL). Si no
se puede comprobar, `revoked` es None y el dominio decide (`signer_revocation_unknown`).
"""
import asyncio
import logging
import time
from collections.abc import Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from asn1crypto import crl as asn1_crl
from asn1crypto import pem
from asn1crypto import x509 as asn1_x509
from pyhanko_certvalidator import CertificateValidator, ValidationContext
from pyhanko_certvalidator.errors import PathBuildingError, RevokedError, ValidationError

from apps.domain.exceptions import DomainError
from apps.domain.signing.rules import SignerCertificateInfo
from apps.domain.signing.verification import SignatureReport

logger = logging.getLogger(__name__)

# Desfase tolerado entre nuestro reloj y el de quien firma la respuesta OCSP/CRL (RENIEC).
_CLOCK_TOLERANCE = timedelta(minutes=5)
_ROOT_SUFFIXES = {".pem", ".crt", ".cer", ".der"}


def _unavailable(detail: str) -> DomainError:
    return DomainError("trust_list_unavailable", detail)


def load_trust_roots(directory: Path | str) -> list[bytes]:
    """Lee las raíces confiables (PEM o DER) de un directorio; falla si no hay ninguna (RN-26.24)."""
    folder = Path(directory)
    if not folder.is_dir():
        raise _unavailable("No se encontró el directorio de raíces confiables.")
    roots: list[bytes] = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in _ROOT_SUFFIXES or not path.is_file():
            continue
        data = path.read_bytes()
        try:
            if pem.detect(data):
                _, _, data = pem.unarmor(data)
            roots.append(asn1_x509.Certificate.load(data).dump())
        except (ValueError, TypeError) as exc:
            logger.warning("Raíz ilegible %s: %s", path.name, type(exc).__name__)
            raise _unavailable(f"La raíz «{path.name}» no es un certificado válido.") from exc
    if not roots:
        raise _unavailable("No hay raíces confiables configuradas.")
    return roots


class PyHankoCertificateTrust:
    def __init__(
        self,
        *,
        trust_roots_der: Sequence[bytes],
        crls_der: Sequence[bytes] = (),
        ocsps_der: Sequence[bytes] = (),
        allow_fetching: bool = False,
    ) -> None:
        self._roots = [asn1_x509.Certificate.load(der) for der in trust_roots_der]
        self._crls = list(crls_der)
        self._ocsps = list(ocsps_der)
        self._allow_fetching = allow_fetching
        self._used: str | None = None  # fuente de revocación realmente usada en la última validación

    def check(self, report: SignatureReport, *, now: datetime) -> SignerCertificateInfo:
        if now.tzinfo is None:
            raise ValueError("`now` debe tener zona horaria")
        if not self._roots:
            raise _unavailable("No hay raíces confiables configuradas.")
        cert = asn1_x509.Certificate.load(report.signer_certificate_der)
        others = [asn1_x509.Certificate.load(der) for der in report.chain_certificates_der]
        trusted, revoked = self._evaluate(cert, others, now)
        return SignerCertificateInfo(
            dni=report.signer_dni or "",
            not_before=report.not_before,
            not_after=report.not_after,
            non_repudiation=report.non_repudiation,
            issuer_trusted=trusted,
            revoked=revoked,
            revocation_method=(self._used or self._source()) if revoked is not None else "none",
        )

    def _source(self) -> str:
        """Fuente de revocación disponible; un OCSP entregado manda sobre la CRL."""
        if self._ocsps:
            return "ocsp"
        return "crl" if self._crls else "none"

    def _context(self, now: datetime, others, mode: str) -> ValidationContext:
        return ValidationContext(
            trust_roots=self._roots,
            other_certs=others,
            crls=self._crls,
            ocsps=self._ocsps,
            moment=now,
            time_tolerance=_CLOCK_TOLERANCE,
            allow_fetching=self._allow_fetching,
            revocation_mode=mode,
        )

    def _validate(self, cert, others, now: datetime, mode: str) -> None:
        context = self._context(now, others, mode)
        validator = CertificateValidator(cert, validation_context=context)
        asyncio.run(validator.async_validate_path())
        # Con consulta por red el origen real solo se conoce al validar: OCSP manda sobre CRL.
        self._used = "ocsp" if context.ocsps else ("crl" if context.crls else None)

    def _evaluate(self, cert, others, now: datetime) -> tuple[bool, bool | None]:
        self._used = None
        try:
            self._validate(cert, others, now, "soft-fail")
        except RevokedError:
            return True, True
        except (PathBuildingError, ValidationError) as exc:
            logger.info("Cadena no confiable: %s", type(exc).__name__)
            return False, None
        try:
            self._validate(cert, others, now, "hard-fail")
        except RevokedError:
            return True, True
        except ValidationError as exc:
            logger.info("Revocación no comprobable: %s", type(exc).__name__)
            return True, None
        return True, False


class DirectoryCertificateTrust:
    """Confianza configurada por directorios, releída en cada validación (RN-26.24).

    Las raíces (`*.pem`, `*.crt`, `*.cer`, `*.der`) y, opcionalmente, las CRL (`*.crl`) se leen
    al validar, de modo que el administrador puede actualizarlas sin reiniciar el servicio.
    Una CRL ilegible se ignora (la revocación queda como desconocida); una raíz ilegible o la
    ausencia de raíces impide validar (`trust_list_unavailable`).
    """

    def __init__(
        self,
        *,
        roots_dir: Path | str,
        crl_dir: Path | str | None = None,
        allow_fetching: bool = False,
        tsl_path: Path | str | None = None,
        tsl_signer_cert_path: Path | str | None = None,
        revocation_attempts: int = 1,
        sleep=time.sleep,
    ) -> None:
        self._roots_dir = Path(roots_dir)
        self._crl_dir = Path(crl_dir) if crl_dir else None
        self._allow_fetching = allow_fetching
        self._tsl_path = Path(tsl_path) if tsl_path else None
        self._tsl_signer_path = Path(tsl_signer_cert_path) if tsl_signer_cert_path else None
        self._attempts = max(revocation_attempts, 1)
        self._sleep = sleep

    def _roots(self, now: datetime) -> list[bytes]:
        """Con TSL configurada manda la TSL vigente y verificada (RN-26.24); si no, el directorio."""
        if self._tsl_path is None:
            return load_trust_roots(self._roots_dir)
        from apps.infrastructure.signing.trust_list import TrustListCache

        if self._tsl_signer_path is None or not self._tsl_signer_path.is_file():
            raise _unavailable("No está configurado el certificado del emisor de la TSL.")
        return TrustListCache(self._tsl_path).roots(
            signer_cert_der=self._tsl_signer_path.read_bytes(), now=now
        )

    def check(self, report: Any, *, now: datetime) -> Any:
        info = None
        for attempt in range(self._attempts):
            trust = PyHankoCertificateTrust(
                trust_roots_der=self._roots(now),
                crls_der=self._load_crls(),
                allow_fetching=self._allow_fetching,
            )
            info = trust.check(report, now=now)
            # Solo se reintenta si la revocación quedó desconocida y hay red que consultar.
            if info.revoked is not None or not self._allow_fetching:
                break
            if attempt + 1 < self._attempts:
                self._sleep(2**attempt)
        return info

    def _load_crls(self) -> list[bytes]:
        if self._crl_dir is None or not self._crl_dir.is_dir():
            return []
        crls: list[bytes] = []
        for path in sorted(self._crl_dir.glob("*.crl")):
            data = path.read_bytes()
            try:
                if pem.detect(data):
                    _, _, data = pem.unarmor(data)
                asn1_crl.CertificateList.load(data).native  # noqa: B018 - valida que se pueda leer
            except (ValueError, TypeError, KeyError):
                logger.warning("CRL ilegible %s: se ignora", path.name)
                continue
            crls.append(data)
        return crls
