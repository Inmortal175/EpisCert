"""`manage.py refresh_trust`: descarga y verifica la TSL y las CRL (RF-26, RN-26.24, RN-26.27)."""
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from tests.unit._signing_fixtures import certificate_der, make_ca, make_crl, make_identity
from tests.unit.test_trust_list import _iso, _service, _tsl_xml, sign_tsl

pytestmark = [pytest.mark.rf("RF-26"), pytest.mark.inv("INV-16")]


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def signer():
    return make_identity("00000001", ca=make_ca())


def _configure(settings, tmp_path, signer, **extra):
    signer_path = tmp_path / "signer.der"
    signer_path.write_bytes(certificate_der(signer.certificate))
    settings.SIGNING_TSL_URL = "https://tsl.example/tsl.xml"
    settings.SIGNING_TSL_PATH = str(tmp_path / "tsl.xml")
    settings.SIGNING_TSL_SIGNER_CERT = str(signer_path)
    settings.SIGNING_CRL_DIR = str(tmp_path / "crl")
    settings.SIGNING_CRL_URLS = extra.get("crl_urls", "")


def _signed(ca, signer) -> bytes:
    xml = _tsl_xml([_service(certificate_der(ca[0]))], next_update=_iso(timedelta(days=30)))
    return sign_tsl(xml, signer)


def test_command_downloads_the_tsl_and_the_crls(tmp_path, settings, ca, signer, monkeypatch):
    _configure(settings, tmp_path, signer, crl_urls="https://crl.example/a.crl")
    crl = make_crl(ca)
    monkeypatch.setattr(
        "apps.api.management.commands.refresh_trust.fetch_with_retry",
        lambda url, **kw: _signed(ca, signer) if url.endswith("tsl.xml") else crl,
    )
    out = StringIO()
    call_command("refresh_trust", stdout=out)

    assert (tmp_path / "tsl.xml").is_file()
    assert len(list((tmp_path / "crl").glob("*.crl"))) == 1
    assert "1" in out.getvalue()


def test_command_fails_loudly_when_the_download_is_not_trustworthy(
    tmp_path, settings, ca, signer, monkeypatch
):
    _configure(settings, tmp_path, signer)
    monkeypatch.setattr(
        "apps.api.management.commands.refresh_trust.fetch_with_retry",
        lambda url, **kw: _signed(ca, signer).replace(b"granted", b"withdrawn"),
    )
    with pytest.raises(CommandError):
        call_command("refresh_trust", stdout=StringIO())
    assert not (tmp_path / "tsl.xml").exists()


def test_command_requires_the_tsl_to_be_configured(settings):
    settings.SIGNING_TSL_URL = ""
    settings.SIGNING_TSL_SIGNER_CERT = ""
    settings.SIGNING_CRL_URLS = ""
    with pytest.raises(CommandError):
        call_command("refresh_trust", stdout=StringIO())
