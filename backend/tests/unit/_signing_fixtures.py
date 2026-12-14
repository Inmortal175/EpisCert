"""Identidades y firmas ficticias para probar la verificación de PDFs firmados (RF-26).

Todo es sintético: una CA y firmantes de prueba generados al vuelo, con el formato del
certificado de RENIEC (`serialNumber = PNOPE-<DNI>`, no repudio). Nunca datos reales.
"""
import io
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from asn1crypto import keys as asn1_keys
from asn1crypto import x509 as asn1_x509
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign import fields, signers
from pyhanko_certvalidator.registry import SimpleCertificateStore

NOW = datetime(2026, 12, 13, 15, 0, tzinfo=UTC)


@dataclass(frozen=True)
class Identity:
    certificate: x509.Certificate
    key: rsa.RSAPrivateKey
    ca_certificate: x509.Certificate


def _name(*pairs: tuple[x509.ObjectIdentifier, str]) -> x509.Name:
    return x509.Name([x509.NameAttribute(oid, value) for oid, value in pairs])


def make_ca() -> tuple[x509.Certificate, rsa.RSAPrivateKey]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = _name((NameOID.COUNTRY_NAME, "PE"), (NameOID.COMMON_NAME, "CA DE PRUEBA"))
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(NOW - timedelta(days=3650))
        .not_valid_after(NOW + timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=False, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .sign(key, hashes.SHA256())
    )
    return certificate, key


def make_identity(
    dni: str = "12345678",
    *,
    given_name: str = "Ana",
    surname: str = "PRUEBA LOPEZ",
    non_repudiation: bool = True,
    key_size: int = 2048,
    valid_days: int = 900,
    ocsp_url: str | None = None,
    ca: tuple[x509.Certificate, rsa.RSAPrivateKey] | None = None,
) -> Identity:
    ca_certificate, ca_key = ca or make_ca()
    key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
    subject = _name(
        (NameOID.COUNTRY_NAME, "PE"),
        (NameOID.SURNAME, surname),
        (NameOID.GIVEN_NAME, given_name),
        (NameOID.SERIAL_NUMBER, f"PNOPE-{dni}"),
        (NameOID.COMMON_NAME, f"{surname} {given_name} FIR {dni} hard"),
    )
    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca_certificate.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(NOW - timedelta(days=100))
        .not_valid_after(NOW + timedelta(days=valid_days))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.CRLDistributionPoints(
                [
                    x509.DistributionPoint(
                        full_name=[x509.UniformResourceIdentifier("http://crl.prueba.invalid/ca.crl")],
                        relative_name=None, reasons=None, crl_issuer=None,
                    )
                ]
            ),
            critical=False,
        )
        .add_extension(
            x509.KeyUsage(
                digital_signature=not non_repudiation, content_commitment=non_repudiation,
                key_encipherment=False, data_encipherment=False, key_agreement=False,
                key_cert_sign=False, crl_sign=False, encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
    )
    if ocsp_url:
        builder = builder.add_extension(
            x509.AuthorityInformationAccess(
                [
                    x509.AccessDescription(
                        x509.oid.AuthorityInformationAccessOID.OCSP,
                        x509.UniformResourceIdentifier(ocsp_url),
                    )
                ]
            ),
            critical=False,
        )
    certificate = builder.sign(ca_key, hashes.SHA256())
    return Identity(certificate=certificate, key=key, ca_certificate=ca_certificate)


def _der(certificate: x509.Certificate) -> bytes:
    return certificate.public_bytes(serialization.Encoding.DER)


def sign_pdf(
    pdf: bytes,
    identity: Identity,
    *,
    field_name: str = "Firma1",
    md_algorithm: str = "sha256",
    subfilter: fields.SigSeedSubFilter = fields.SigSeedSubFilter.PADES,
    embed_roots: bool = False,
) -> bytes:
    """Añade una firma PAdES como actualización incremental (el PDF original queda como prefijo)."""
    registry = SimpleCertificateStore()
    registry.register(asn1_x509.Certificate.load(_der(identity.ca_certificate)))
    signer = signers.SimpleSigner(
        signing_cert=asn1_x509.Certificate.load(_der(identity.certificate)),
        signing_key=asn1_keys.PrivateKeyInfo.load(
            identity.key.private_bytes(
                serialization.Encoding.DER,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        ),
        cert_registry=registry,
        embed_roots=embed_roots,
    )
    metadata = signers.PdfSignatureMetadata(
        field_name=field_name, md_algorithm=md_algorithm, subfilter=subfilter
    )
    writer = IncrementalPdfFileWriter(io.BytesIO(pdf))
    output = signers.PdfSigner(metadata, signer=signer).sign_pdf(writer)
    return output.getvalue()


def make_crl(
    ca: tuple[x509.Certificate, rsa.RSAPrivateKey],
    revoked_serials: tuple[int, ...] = (),
    *,
    next_update_days: int = 7,
) -> bytes:
    """CRL DER emitida por la CA de prueba, vigente alrededor de `NOW`."""
    ca_certificate, ca_key = ca
    builder = (
        x509.CertificateRevocationListBuilder()
        .issuer_name(ca_certificate.subject)
        .last_update(NOW - timedelta(days=max(1, 1 - next_update_days + 1)))
        .next_update(NOW + timedelta(days=next_update_days))
    )
    for serial in revoked_serials:
        builder = builder.add_revoked_certificate(
            x509.RevokedCertificateBuilder()
            .serial_number(serial)
            .revocation_date(NOW - timedelta(hours=2))
            .build()
        )
    return builder.sign(ca_key, hashes.SHA256()).public_bytes(serialization.Encoding.DER)


def certificate_der(certificate: x509.Certificate) -> bytes:
    return _der(certificate)
