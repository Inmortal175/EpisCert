"""Caché y reintento de la TSL y de la revocación (RF-26, RN-26.24, RN-26.27). Sin red."""
from datetime import timedelta
from urllib.error import URLError

import pytest

from apps.domain.exceptions import DomainError
from apps.infrastructure.signing import certificate_trust
from apps.infrastructure.signing.certificate_trust import DirectoryCertificateTrust
from apps.infrastructure.signing.trust_list import TrustListCache, fetch_with_retry
from tests.unit._signing_fixtures import NOW, certificate_der, make_ca, make_identity
from tests.unit.test_certificate_trust import _report
from tests.unit.test_trust_list import _iso, _service, _tsl_xml, sign_tsl

pytestmark = [pytest.mark.rf("RF-26"), pytest.mark.inv("INV-16")]


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def signer():
    return make_identity("00000001", ca=make_ca())


def _signed(ca, signer, days=30) -> bytes:
    xml = _tsl_xml([_service(certificate_der(ca[0]))], next_update=_iso(timedelta(days=days)))
    return sign_tsl(xml, signer)


class _Response:
    def __init__(self, data: bytes):
        self._data = data

    def read(self, n=-1):
        return self._data if n < 0 else self._data[:n]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_fetch_retries_until_the_server_answers():
    calls = []

    def opener(url, timeout):
        calls.append(url)
        if len(calls) < 3:
            raise URLError("caído")
        return _Response(b"datos")

    data = fetch_with_retry("https://x/tsl.xml", attempts=3, backoff=0, opener=opener, sleep=lambda s: None)
    assert data == b"datos" and len(calls) == 3


def test_fetch_gives_up_after_the_attempts_and_reports_unavailable():
    def opener(url, timeout):
        raise URLError("caído")

    with pytest.raises(DomainError) as exc:
        fetch_with_retry("https://x/tsl.xml", attempts=2, backoff=0, opener=opener, sleep=lambda s: None)
    assert exc.value.code == "trust_list_unavailable"


def test_fetch_refuses_schemes_other_than_http_and_https():
    with pytest.raises(DomainError):
        fetch_with_retry("file:///etc/passwd", attempts=1, backoff=0, opener=lambda u, timeout: None)


def test_refresh_stores_the_list_and_roots_reads_it_back(tmp_path, ca, signer):
    cache = TrustListCache(tmp_path / "tsl.xml")
    signer_der = certificate_der(signer.certificate)
    count = cache.refresh(
        "https://x/tsl.xml", signer_cert_der=signer_der, now=NOW, fetch=lambda url: _signed(ca, signer)
    )
    assert count == 1
    assert cache.roots(signer_cert_der=signer_der, now=NOW) == [certificate_der(ca[0])]


def test_a_failed_refresh_keeps_the_previous_valid_list(tmp_path, ca, signer):
    cache = TrustListCache(tmp_path / "tsl.xml")
    signer_der = certificate_der(signer.certificate)
    cache.refresh("u", signer_cert_der=signer_der, now=NOW, fetch=lambda url: _signed(ca, signer))

    with pytest.raises(DomainError):
        cache.refresh("u", signer_cert_der=signer_der, now=NOW, fetch=lambda url: b"basura")

    assert cache.roots(signer_cert_der=signer_der, now=NOW) == [certificate_der(ca[0])]


def test_a_tampered_download_never_replaces_the_cache(tmp_path, ca, signer):
    cache = TrustListCache(tmp_path / "tsl.xml")
    signer_der = certificate_der(signer.certificate)
    tampered = _signed(ca, signer).replace(b"granted", b"withdrawn")
    with pytest.raises(DomainError):
        cache.refresh("u", signer_cert_der=signer_der, now=NOW, fetch=lambda url: tampered)
    assert not (tmp_path / "tsl.xml").exists()


def test_roots_fails_when_there_is_no_cached_list_or_it_expired(tmp_path, ca, signer):
    cache = TrustListCache(tmp_path / "tsl.xml")
    signer_der = certificate_der(signer.certificate)
    with pytest.raises(DomainError) as missing:
        cache.roots(signer_cert_der=signer_der, now=NOW)
    assert missing.value.code == "trust_list_unavailable"

    cache.refresh("u", signer_cert_der=signer_der, now=NOW, fetch=lambda url: _signed(ca, signer, 1))
    with pytest.raises(DomainError) as expired:
        cache.roots(signer_cert_der=signer_der, now=NOW + timedelta(days=2))
    assert expired.value.code == "trust_list_unavailable"


def test_directory_trust_uses_the_tsl_instead_of_the_roots_directory(tmp_path, ca, signer):
    ana = make_identity("12345678", ca=ca)
    signer_path = tmp_path / "signer.der"
    signer_path.write_bytes(certificate_der(signer.certificate))
    tsl_path = tmp_path / "tsl.xml"
    tsl_path.write_bytes(_signed(ca, signer))

    trust = DirectoryCertificateTrust(
        roots_dir=tmp_path / "no-hay-raices", tsl_path=tsl_path, tsl_signer_cert_path=signer_path
    )
    info = trust.check(_report(ana), now=NOW)
    assert info.issuer_trusted is True


def test_directory_trust_rejects_when_the_tsl_is_configured_but_unusable(tmp_path, ca, signer):
    ana = make_identity("12345678", ca=ca)
    signer_path = tmp_path / "signer.der"
    signer_path.write_bytes(certificate_der(signer.certificate))
    trust = DirectoryCertificateTrust(
        roots_dir=tmp_path, tsl_path=tmp_path / "no-existe.xml", tsl_signer_cert_path=signer_path
    )
    with pytest.raises(DomainError) as exc:
        trust.check(_report(ana), now=NOW)
    assert exc.value.code == "trust_list_unavailable"


def test_unknown_revocation_is_retried_when_fetching_is_allowed(tmp_path, ca, monkeypatch):
    ana = make_identity("12345678", ca=ca)
    (tmp_path / "root.der").write_bytes(certificate_der(ca[0]))
    results = []

    def fake_check(self, report, *, now):
        info = real_check(self, report, now=now)
        results.append(info)
        return info

    real_check = certificate_trust.PyHankoCertificateTrust.check
    monkeypatch.setattr(certificate_trust.PyHankoCertificateTrust, "check", fake_check)
    trust = DirectoryCertificateTrust(
        roots_dir=tmp_path, allow_fetching=False, revocation_attempts=3, sleep=lambda s: None
    )
    trust._allow_fetching = True  # sin red real: cada consulta queda "desconocida"
    monkeypatch.setattr(
        certificate_trust.PyHankoCertificateTrust, "_validate",
        lambda self, cert, others, now, mode: (_ for _ in ()).throw(
            certificate_trust.ValidationError("sin red")
        ) if mode == "hard-fail" else None,
    )
    info = trust.check(_report(ana), now=NOW)
    assert info.revoked is None and len(results) == 3
