"""Validación de confianza y revocación del certificado del firmante (RF-26, INV-16, RN-26.6, RN-26.27).

Sin red: la revocación se resuelve con CRL entregadas a mano. Todo sintético.
"""
from datetime import timedelta

import pytest

from apps.domain.exceptions import DomainError
from apps.domain.signing.rules import SignatureProfile, validate_signer_certificate
from apps.domain.signing.verification import SignatureReport
from apps.infrastructure.signing.certificate_trust import (
    PyHankoCertificateTrust,
    load_trust_roots,
)
from tests.unit._signing_fixtures import (
    NOW,
    Identity,
    certificate_der,
    make_ca,
    make_crl,
    make_identity,
)

pytestmark = [pytest.mark.rf("RF-26"), pytest.mark.inv("INV-16")]

PROFILE = SignatureProfile("ETSI.CAdES.detached", "sha256", 2048, True)


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def ana(ca) -> Identity:
    return make_identity("12345678", ca=ca)


def _report(identity: Identity, *, chain: tuple[bytes, ...] = ()) -> SignatureReport:
    cert = identity.certificate
    return SignatureReport(
        profile=PROFILE,
        signer_dni="12345678",
        signer_name="Ana PRUEBA LOPEZ",
        signer_certificate_der=certificate_der(cert),
        certificate_fingerprint="00" * 32,
        certificate_serial=format(cert.serial_number, "X"),
        non_repudiation=True,
        not_before=cert.not_valid_before_utc,
        not_after=cert.not_valid_after_utc,
        chain_certificates_der=chain,
        timestamp_time=None,
    )


def _trust(ca, crls=(), **kwargs) -> PyHankoCertificateTrust:
    return PyHankoCertificateTrust(
        trust_roots_der=[certificate_der(ca[0])], crls_der=list(crls), **kwargs
    )


def test_check_trusts_a_chain_that_reaches_a_configured_root_and_is_not_revoked(ca, ana):
    info = _trust(ca, [make_crl(ca)]).check(_report(ana), now=NOW)
    assert (info.issuer_trusted, info.revoked) == (True, False)
    assert info.dni == "12345678"
    assert info.non_repudiation is True
    validate_signer_certificate(info, now=NOW)  # el dominio lo acepta


def test_check_does_not_trust_a_certificate_from_an_unknown_authority(ca, ana):
    other_ca = make_ca()
    info = _trust((other_ca[0], other_ca[1]), [make_crl(other_ca)]).check(_report(ana), now=NOW)
    assert info.issuer_trusted is False
    with pytest.raises(DomainError) as exc:
        validate_signer_certificate(info, now=NOW)
    assert exc.value.code == "signer_certificate_invalid"


def test_check_reports_a_certificate_listed_in_the_crl_as_revoked(ca, ana):
    crl = make_crl(ca, (ana.certificate.serial_number,))
    info = _trust(ca, [crl]).check(_report(ana), now=NOW)
    assert (info.issuer_trusted, info.revoked) == (True, True)
    with pytest.raises(DomainError) as exc:
        validate_signer_certificate(info, now=NOW)
    assert exc.value.code == "signer_certificate_invalid"


def test_check_reports_unknown_revocation_when_no_status_source_is_available(ca, ana):
    info = _trust(ca).check(_report(ana), now=NOW)
    assert (info.issuer_trusted, info.revoked) == (True, None)
    with pytest.raises(DomainError) as exc:
        validate_signer_certificate(info, now=NOW)
    assert exc.value.code == "signer_revocation_unknown"
    validate_signer_certificate(info, now=NOW, tolerate_unknown_revocation=True)


def test_check_reports_unknown_revocation_when_the_crl_is_stale(ca, ana):
    stale = make_crl(ca, next_update_days=-3)  # next_update ya pasó
    assert _trust(ca, [stale]).check(_report(ana), now=NOW).revoked is None


def test_check_ignores_extra_embedded_certificates_that_are_not_part_of_the_chain(ca):
    extra = make_identity("00000000", ca=ca)  # certificado ajeno a la cadena de `leaf`
    leaf = make_identity("12345678", ca=ca)
    info = _trust(ca, [make_crl(ca)]).check(
        _report(leaf, chain=(certificate_der(extra.certificate),)), now=NOW
    )
    assert info.issuer_trusted is True


def test_check_copies_validity_and_usage_from_the_report(ca):
    weak = make_identity("33334444", non_repudiation=False, ca=ca)
    report = _report(weak)
    report = SignatureReport(**{**report.__dict__, "non_repudiation": False})
    info = _trust(ca, [make_crl(ca)]).check(report, now=NOW)
    assert info.non_repudiation is False
    assert (info.not_before, info.not_after) == (report.not_before, report.not_after)


def test_check_rejects_without_any_trust_root():
    ca = make_ca()
    with pytest.raises(DomainError) as exc:
        PyHankoCertificateTrust(trust_roots_der=[]).check(
            _report(make_identity(ca=ca)), now=NOW
        )
    assert exc.value.code == "trust_list_unavailable"


def test_check_treats_an_expired_chain_certificate_as_untrusted(ca):
    expired_root = make_ca()
    # La raíz de prueba vence dentro de 10 años: consultar en 2040 la deja vencida.
    leaf = make_identity("55556666", ca=expired_root)
    info = _trust(expired_root, [make_crl(expired_root)]).check(
        _report(leaf), now=NOW + timedelta(days=365 * 15)
    )
    assert info.issuer_trusted is False


def test_check_requires_a_timezone_aware_moment(ca, ana):
    with pytest.raises(ValueError):
        _trust(ca).check(_report(ana), now=NOW.replace(tzinfo=None))


# --- Carga de raíces (RN-26.24) -----------------------------------------------------------


def _write(path, certificate, pem: bool):
    from cryptography.hazmat.primitives import serialization

    encoding = serialization.Encoding.PEM if pem else serialization.Encoding.DER
    path.write_bytes(certificate.public_bytes(encoding))


def test_load_trust_roots_reads_pem_and_der_files_from_a_directory(tmp_path):
    first, second = make_ca()[0], make_ca()[0]
    _write(tmp_path / "a.pem", first, pem=True)
    _write(tmp_path / "b.cer", second, pem=False)
    (tmp_path / "notas.txt").write_text("ignorar")
    roots = load_trust_roots(tmp_path)
    assert sorted(roots) == sorted([certificate_der(first), certificate_der(second)])


def test_load_trust_roots_fails_when_the_directory_is_missing_or_empty(tmp_path):
    for target in (tmp_path / "no-existe", tmp_path):
        with pytest.raises(DomainError) as exc:
            load_trust_roots(target)
        assert exc.value.code == "trust_list_unavailable"


def test_load_trust_roots_fails_on_a_file_that_is_not_a_certificate(tmp_path):
    (tmp_path / "roto.pem").write_text("-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n")
    with pytest.raises(DomainError) as exc:
        load_trust_roots(tmp_path)
    assert exc.value.code == "trust_list_unavailable"


def test_check_reports_the_revocation_source_that_was_available(ca, ana):
    assert _trust(ca, [make_crl(ca)]).check(_report(ana), now=NOW).revocation_method == "crl"
    assert _trust(ca).check(_report(ana), now=NOW).revocation_method == "none"
    with_ocsp = PyHankoCertificateTrust(
        trust_roots_der=[certificate_der(ca[0])], crls_der=[make_crl(ca)], ocsps_der=[b"x"]
    )
    # Un OCSP entregado manda sobre la CRL; aquí solo se comprueba el reporte, no su validez.
    assert with_ocsp._source() == "ocsp"


def _ocsp_good(ca, identity, *, this_update):
    """Respuesta OCSP «good» firmada por la CA de prueba, con `this_update` a elección."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.x509 import ocsp

    builder = (
        ocsp.OCSPResponseBuilder()
        .add_response(
            cert=identity.certificate,
            issuer=ca[0],
            algorithm=hashes.SHA1(),
            cert_status=ocsp.OCSPCertStatus.GOOD,
            this_update=this_update,
            next_update=this_update + timedelta(days=1),
            revocation_time=None,
            revocation_reason=None,
        )
        .responder_id(ocsp.OCSPResponderEncoding.HASH, ca[0])
    )
    return builder.sign(ca[1], hashes.SHA256()).public_bytes(serialization.Encoding.DER)


def test_an_ocsp_response_slightly_ahead_of_our_clock_is_still_accepted(ca):
    """RENIEC fecha su respuesta unos segundos por delante del reloj local (desfase normal)."""
    ana = make_identity("12345678", ca=ca, ocsp_url="http://ocsp.prueba.invalid")
    ocsp_der = _ocsp_good(ca, ana, this_update=NOW + timedelta(seconds=30))
    trust = PyHankoCertificateTrust(
        trust_roots_der=[certificate_der(ca[0])], ocsps_der=[ocsp_der]
    )

    info = trust.check(_report(ana), now=NOW)

    assert info.issuer_trusted is True
    assert info.revoked is False
    assert info.revocation_method == "ocsp"
