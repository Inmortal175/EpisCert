"""Confianza configurada por directorio: raíces y CRL se leen al validar (RF-26, RN-26.6, RN-26.24)."""
import pytest
from cryptography.hazmat.primitives import serialization

from apps.domain.exceptions import DomainError
from apps.infrastructure.signing.certificate_trust import DirectoryCertificateTrust
from tests.unit._signing_fixtures import NOW, make_ca, make_crl, make_identity
from tests.unit.test_certificate_trust import _report

pytestmark = [pytest.mark.rf("RF-26"), pytest.mark.inv("INV-16")]


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def ana(ca):
    return make_identity("12345678", ca=ca)


def _write_root(directory, ca, name="root.pem"):
    directory.mkdir(exist_ok=True)
    (directory / name).write_bytes(ca[0].public_bytes(serialization.Encoding.PEM))


def test_check_reads_the_roots_and_crls_from_their_directories(tmp_path, ca, ana):
    roots, crls = tmp_path / "roots", tmp_path / "crl"
    _write_root(roots, ca)
    crls.mkdir()
    (crls / "reniec.crl").write_bytes(make_crl(ca))
    info = DirectoryCertificateTrust(roots_dir=roots, crl_dir=crls).check(_report(ana), now=NOW)
    assert (info.issuer_trusted, info.revoked) == (True, False)


def test_a_root_added_later_is_picked_up_without_restarting(tmp_path, ca, ana):
    roots = tmp_path / "roots"
    roots.mkdir()
    trust = DirectoryCertificateTrust(roots_dir=roots)
    with pytest.raises(DomainError) as exc:
        trust.check(_report(ana), now=NOW)
    assert exc.value.code == "trust_list_unavailable"
    _write_root(roots, ca)
    assert trust.check(_report(ana), now=NOW).issuer_trusted is True


def test_a_missing_roots_directory_is_trust_list_unavailable(tmp_path, ana):
    with pytest.raises(DomainError) as exc:
        DirectoryCertificateTrust(roots_dir=tmp_path / "no-existe").check(_report(ana), now=NOW)
    assert exc.value.code == "trust_list_unavailable"


def test_without_crl_directory_or_fetching_revocation_is_unknown(tmp_path, ca, ana):
    roots = tmp_path / "roots"
    _write_root(roots, ca)
    info = DirectoryCertificateTrust(roots_dir=roots).check(_report(ana), now=NOW)
    assert (info.issuer_trusted, info.revoked) == (True, None)


def test_an_unreadable_crl_file_is_ignored_not_fatal(tmp_path, ca, ana):
    roots, crls = tmp_path / "roots", tmp_path / "crl"
    _write_root(roots, ca)
    crls.mkdir()
    (crls / "roto.crl").write_bytes(b"no es una crl")
    info = DirectoryCertificateTrust(roots_dir=roots, crl_dir=crls).check(_report(ana), now=NOW)
    assert info.revoked is None
