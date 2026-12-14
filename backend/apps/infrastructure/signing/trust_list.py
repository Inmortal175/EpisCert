"""TSL oficial (ETSI TS 119 612): integridad, vigencia y autoridades de certificación (RN-26.24).

La TSL solo se acepta si (1) es XML bien formado sin entidades externas, (2) su firma XMLDSig
envuelta verifica contra el certificado del emisor anclado por configuración, (3) `NextUpdate`
no pasó y (4) declara al menos una CA vigente. En cualquier otro caso se rechaza con
`trust_list_unavailable`: no se degrada a "confiar igual".
"""
import base64
import hashlib
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import urlopen

from asn1crypto import pem
from asn1crypto import x509 as asn1_x509
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from lxml import etree

from apps.domain.exceptions import DomainError

logger = logging.getLogger(__name__)

TSL_NS = "http://uri.etsi.org/02231/v2#"
DS_NS = "http://www.w3.org/2000/09/xmldsig#"
_EXC_C14N = "http://www.w3.org/2001/10/xml-exc-c14n#"
_ENVELOPED = "http://www.w3.org/2000/09/xmldsig#enveloped-signature"
_SHA256_DIGEST = "http://www.w3.org/2001/04/xmlenc#sha256"
_RSA_SHA256 = "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256"
_CA_SERVICE_SUFFIXES = ("/Svctype/CA/QC", "/Svctype/CA/PKC")
_GRANTED_SUFFIXES = ("/Svcstatus/granted", "/Svcstatus/recognisedatnationallevel")
_MAX_BYTES = 8 * 1024 * 1024


def _unavailable(detail: str) -> DomainError:
    return DomainError("trust_list_unavailable", f"La lista de confianza no es utilizable: {detail}")


def _tag(ns: str, name: str) -> str:
    return f"{{{ns}}}{name}"


def _parse(xml: bytes):
    if len(xml) > _MAX_BYTES:
        raise _unavailable("tamaño excesivo.")
    parser = etree.XMLParser(
        resolve_entities=False, no_network=True, load_dtd=False, dtd_validation=False,
        huge_tree=False,
    )
    try:
        root = etree.fromstring(xml, parser)
    except etree.XMLSyntaxError as exc:
        raise _unavailable("no es un XML válido.") from exc
    if root.getroottree().docinfo.doctype:
        raise _unavailable("no se admite DOCTYPE.")
    return root


def _signer_certificate(der_or_pem: bytes) -> x509.Certificate:
    data = der_or_pem
    if pem.detect(data):
        _, _, data = pem.unarmor(data)
    try:
        return x509.load_der_x509_certificate(data)
    except ValueError as exc:
        raise _unavailable("el certificado del emisor configurado es ilegible.") from exc


def _c14n(node) -> bytes:
    return etree.tostring(node, method="c14n", exclusive=True)


def _verify_signature(root, signer: x509.Certificate) -> None:
    """XMLDSig envuelta, RSA-SHA256, un único `Reference` a todo el documento."""
    signatures = root.findall(_tag(DS_NS, "Signature"))
    if len(signatures) != 1:
        raise _unavailable("la firma no está o no es única.")
    signature = signatures[0]
    signed_info = signature.find(_tag(DS_NS, "SignedInfo"))
    value = signature.find(_tag(DS_NS, "SignatureValue"))
    if signed_info is None or value is None or not (value.text or "").strip():
        raise _unavailable("la firma está incompleta.")
    if signed_info.find(_tag(DS_NS, "CanonicalizationMethod")).get("Algorithm") != _EXC_C14N:
        raise _unavailable("canonicalización no admitida.")
    if signed_info.find(_tag(DS_NS, "SignatureMethod")).get("Algorithm") != _RSA_SHA256:
        raise _unavailable("algoritmo de firma no admitido.")
    references = signed_info.findall(_tag(DS_NS, "Reference"))
    if len(references) != 1 or references[0].get("URI") != "":
        raise _unavailable("la firma no cubre todo el documento.")
    reference = references[0]
    if reference.find(_tag(DS_NS, "DigestMethod")).get("Algorithm") != _SHA256_DIGEST:
        raise _unavailable("resumen no admitido.")
    transforms = [
        t.get("Algorithm") for t in reference.iter(_tag(DS_NS, "Transform"))
    ]
    if _ENVELOPED not in transforms or any(t not in (_ENVELOPED, _EXC_C14N) for t in transforms):
        raise _unavailable("transformaciones no admitidas.")

    # Digest del documento sin la firma (transformación `enveloped-signature`).
    parent = signature.getparent()
    index = parent.index(signature)
    tail = signature.tail
    parent.remove(signature)
    try:
        digest = hashlib.sha256(_c14n(root)).digest()
    finally:
        signature.tail = tail
        parent.insert(index, signature)
    expected = reference.find(_tag(DS_NS, "DigestValue")).text or ""
    try:
        if base64.b64decode(expected.strip(), validate=True) != digest:
            raise _unavailable("el contenido fue alterado.")
        raw = base64.b64decode(value.text.strip(), validate=False)
    except ValueError as exc:
        raise _unavailable("la firma no está bien codificada.") from exc
    try:
        signer.public_key().verify(raw, _c14n(signed_info), padding.PKCS1v15(), hashes.SHA256())
    except (InvalidSignature, TypeError, AttributeError) as exc:
        raise _unavailable("la firma no corresponde al emisor configurado.") from exc


def _next_update(root) -> datetime:
    node = root.find(f"{_tag(TSL_NS, 'SchemeInformation')}/{_tag(TSL_NS, 'NextUpdate')}/"
                     f"{_tag(TSL_NS, 'dateTime')}")
    if node is None or not (node.text or "").strip():
        raise _unavailable("no declara su próxima actualización.")
    try:
        parsed = datetime.fromisoformat(node.text.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise _unavailable("la fecha de próxima actualización es inválida.") from exc
    if parsed.tzinfo is None:
        raise _unavailable("la fecha de próxima actualización no trae zona horaria.")
    return parsed


def _authorities(root) -> list[bytes]:
    found: list[bytes] = []
    for service in root.iter(_tag(TSL_NS, "ServiceInformation")):
        kind = (service.findtext(_tag(TSL_NS, "ServiceTypeIdentifier")) or "").strip()
        status = (service.findtext(_tag(TSL_NS, "ServiceStatus")) or "").strip()
        if not kind.endswith(_CA_SERVICE_SUFFIXES) or not status.endswith(_GRANTED_SUFFIXES):
            continue
        for node in service.iter(_tag(TSL_NS, "X509Certificate")):
            try:
                der = base64.b64decode("".join((node.text or "").split()), validate=True)
                asn1_x509.Certificate.load(der).native  # noqa: B018 - valida que se pueda leer
            except (ValueError, TypeError, KeyError):
                logger.warning("Certificado ilegible en la TSL: se omite")
                continue
            if der not in found:
                found.append(der)
    return found


def parse_trust_list(xml: bytes, *, now: datetime, signer_cert_der: bytes) -> list[bytes]:
    """Valida la TSL y devuelve los certificados (DER) de las CA con estado vigente."""
    if now.tzinfo is None:
        raise ValueError("`now` debe tener zona horaria")
    root = _parse(xml)
    _verify_signature(root, _signer_certificate(signer_cert_der))
    if _next_update(root) <= now:
        raise _unavailable("está vencida.")
    authorities = _authorities(root)
    if not authorities:
        raise _unavailable("no declara ninguna autoridad de certificación vigente.")
    return authorities


def fetch_with_retry(
    url: str,
    *,
    attempts: int = 3,
    backoff: float = 1.0,
    timeout: float = 20.0,
    opener=None,
    sleep=time.sleep,
) -> bytes:
    """Descarga `url` (solo http/https) con reintentos y espera creciente."""
    if urlparse(url).scheme not in ("http", "https"):
        raise _unavailable("la dirección debe ser http o https.")
    opener = opener or urlopen  # noqa: S310 - el esquema se validó arriba
    last: Exception | None = None
    for attempt in range(max(attempts, 1)):
        try:
            with opener(url, timeout=timeout) as response:
                data = response.read(_MAX_BYTES + 1)
            if len(data) > _MAX_BYTES:
                raise _unavailable("tamaño excesivo.")
            return data
        except (URLError, OSError, TimeoutError) as exc:
            last = exc
            logger.warning("Descarga fallida (%s/%s): %s", attempt + 1, attempts, type(exc).__name__)
            if attempt + 1 < attempts:
                sleep(backoff * (2**attempt))
    raise _unavailable("no se pudo descargar.") from last


class TrustListCache:
    """TSL guardada en disco. Solo se reemplaza por una lista que ya verificó (RN-26.24)."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def refresh(self, url: str, *, signer_cert_der: bytes, now: datetime, fetch=None) -> int:
        data = (fetch or fetch_with_retry)(url)
        count = len(parse_trust_list(data, now=now, signer_cert_der=signer_cert_der))
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temp = self._path.with_suffix(self._path.suffix + ".tmp")
        temp.write_bytes(data)
        os.replace(temp, self._path)
        return count

    def roots(self, *, signer_cert_der: bytes, now: datetime) -> list[bytes]:
        if not self._path.is_file():
            raise _unavailable("aún no se ha descargado.")
        return parse_trust_list(self._path.read_bytes(), now=now, signer_cert_der=signer_cert_der)
