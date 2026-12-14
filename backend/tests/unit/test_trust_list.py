"""TSL oficial: integridad (XMLDSig), vigencia y extracción de CA (RF-26, RN-26.24).

Todo sintético: la TSL se firma en la prueba con un certificado propio, que hace de
firmante anclado (`SIGNING_TSL_SIGNER_CERT`). No se usa ninguna TSL real de INDECOPI.
"""
import base64
import hashlib
from datetime import timedelta

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from lxml import etree

from apps.domain.exceptions import DomainError
from apps.infrastructure.signing.trust_list import parse_trust_list
from tests.unit._signing_fixtures import NOW, certificate_der, make_ca, make_identity

pytestmark = [pytest.mark.rf("RF-26"), pytest.mark.inv("INV-16")]

TSL = "http://uri.etsi.org/02231/v2#"
DS = "http://www.w3.org/2000/09/xmldsig#"
CA_QC = "http://uri.etsi.org/TrstSvc/Svctype/CA/QC"
GRANTED = "http://uri.etsi.org/TrstSvc/TrustedList/Svcstatus/granted"
WITHDRAWN = "http://uri.etsi.org/TrstSvc/TrustedList/Svcstatus/withdrawn"


def _b64(der: bytes) -> str:
    return base64.b64encode(der).decode()


def _service(der: bytes, *, kind: str = CA_QC, status: str = GRANTED) -> str:
    return f"""<TSPService><ServiceInformation>
<ServiceTypeIdentifier>{kind}</ServiceTypeIdentifier>
<ServiceStatus>{status}</ServiceStatus>
<ServiceDigitalIdentity><DigitalId><X509Certificate>{_b64(der)}</X509Certificate></DigitalId>
</ServiceDigitalIdentity></ServiceInformation></TSPService>"""


def _tsl_xml(services: list[str], *, next_update: str) -> bytes:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<TrustServiceStatusList xmlns="{TSL}" xmlns:ds="{DS}" Id="tsl">
<SchemeInformation><ListIssueDateTime>2026-01-01T00:00:00Z</ListIssueDateTime>
<NextUpdate><dateTime>{next_update}</dateTime></NextUpdate></SchemeInformation>
<TrustServiceProviderList><TrustServiceProvider><TSPServices>{"".join(services)}</TSPServices>
</TrustServiceProvider></TrustServiceProviderList></TrustServiceStatusList>""".encode()


def _c14n(node) -> bytes:
    return etree.tostring(node, method="c14n", exclusive=True)


def sign_tsl(xml: bytes, signer) -> bytes:
    """Firma envuelta RSA-SHA256 con c14n exclusiva, la forma que usan las TSL de ETSI."""
    root = etree.fromstring(xml)
    digest = base64.b64encode(hashlib.sha256(_c14n(root)).digest()).decode()
    signature = etree.fromstring(
        f"""<ds:Signature xmlns:ds="{DS}"><ds:SignedInfo>
<ds:CanonicalizationMethod Algorithm="http://www.w3.org/2001/10/xml-exc-c14n#"/>
<ds:SignatureMethod Algorithm="http://www.w3.org/2001/04/xmldsig-more#rsa-sha256"/>
<ds:Reference URI=""><ds:Transforms>
<ds:Transform Algorithm="http://www.w3.org/2000/09/xmldsig#enveloped-signature"/>
<ds:Transform Algorithm="http://www.w3.org/2001/10/xml-exc-c14n#"/></ds:Transforms>
<ds:DigestMethod Algorithm="http://www.w3.org/2001/04/xmlenc#sha256"/>
<ds:DigestValue>{digest}</ds:DigestValue></ds:Reference></ds:SignedInfo>
<ds:SignatureValue/><ds:KeyInfo><ds:X509Data>
<ds:X509Certificate>{_b64(certificate_der(signer.certificate))}</ds:X509Certificate>
</ds:X509Data></ds:KeyInfo></ds:Signature>""".encode()
    )
    root.append(signature)
    signed_info = signature.find(f"{{{DS}}}SignedInfo")
    value = signer.key.sign(_c14n(signed_info), padding.PKCS1v15(), hashes.SHA256())
    signature.find(f"{{{DS}}}SignatureValue").text = base64.b64encode(value).decode()
    return etree.tostring(root)


@pytest.fixture(scope="module")
def ca():
    return make_ca()


@pytest.fixture(scope="module")
def signer():
    return make_identity("00000001", ca=make_ca())


def _iso(delta: timedelta) -> str:
    return (NOW + delta).strftime("%Y-%m-%dT%H:%M:%SZ")


def _signed(ca, signer, **kwargs) -> bytes:
    xml = _tsl_xml(
        [_service(certificate_der(ca[0]))], next_update=kwargs.get("next_update", _iso(timedelta(days=30)))
    )
    return sign_tsl(xml, signer)


def test_parse_returns_the_ca_certificates_of_granted_services(ca, signer):
    roots = parse_trust_list(
        _signed(ca, signer), now=NOW, signer_cert_der=certificate_der(signer.certificate)
    )
    assert roots == [certificate_der(ca[0])]


def test_parse_ignores_withdrawn_and_non_ca_services(ca, signer):
    other = make_ca()
    xml = _tsl_xml(
        [
            _service(certificate_der(ca[0])),
            _service(certificate_der(other[0]), status=WITHDRAWN),
            _service(certificate_der(make_ca()[0]), kind="http://uri.etsi.org/TrstSvc/Svctype/TSA"),
        ],
        next_update=_iso(timedelta(days=30)),
    )
    roots = parse_trust_list(
        sign_tsl(xml, signer), now=NOW, signer_cert_der=certificate_der(signer.certificate)
    )
    assert roots == [certificate_der(ca[0])]


def test_parse_rejects_an_expired_list(ca, signer):
    with pytest.raises(DomainError) as exc:
        parse_trust_list(
            _signed(ca, signer, next_update=_iso(timedelta(days=-1))),
            now=NOW,
            signer_cert_der=certificate_der(signer.certificate),
        )
    assert exc.value.code == "trust_list_unavailable"


def test_parse_rejects_a_tampered_list(ca, signer):
    tampered = _signed(ca, signer).replace(b"granted", b"withdrawn")
    with pytest.raises(DomainError) as exc:
        parse_trust_list(tampered, now=NOW, signer_cert_der=certificate_der(signer.certificate))
    assert exc.value.code == "trust_list_unavailable"


def test_parse_rejects_a_list_signed_by_an_unpinned_certificate(ca, signer):
    stranger = make_identity("00000002", ca=make_ca())
    with pytest.raises(DomainError) as exc:
        parse_trust_list(
            _signed(ca, stranger), now=NOW, signer_cert_der=certificate_der(signer.certificate)
        )
    assert exc.value.code == "trust_list_unavailable"


def test_parse_rejects_an_unsigned_list(ca, signer):
    xml = _tsl_xml([_service(certificate_der(ca[0]))], next_update=_iso(timedelta(days=30)))
    with pytest.raises(DomainError) as exc:
        parse_trust_list(xml, now=NOW, signer_cert_der=certificate_der(signer.certificate))
    assert exc.value.code == "trust_list_unavailable"


def test_parse_rejects_malformed_xml_and_external_entities(signer):
    evil = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><x>&e;</x>'
    for payload in (b"no es xml", evil):
        with pytest.raises(DomainError) as exc:
            parse_trust_list(
                payload, now=NOW, signer_cert_der=certificate_der(signer.certificate)
            )
        assert exc.value.code == "trust_list_unavailable"


def test_parse_rejects_a_list_with_no_usable_authority(signer):
    xml = _tsl_xml([], next_update=_iso(timedelta(days=30)))
    with pytest.raises(DomainError) as exc:
        parse_trust_list(
            sign_tsl(xml, signer), now=NOW, signer_cert_der=certificate_der(signer.certificate)
        )
    assert exc.value.code == "trust_list_unavailable"


def test_parse_accepts_the_signer_certificate_in_pem(ca, signer):
    pem = signer.certificate.public_bytes(serialization.Encoding.PEM)
    roots = parse_trust_list(_signed(ca, signer), now=NOW, signer_cert_der=pem)
    assert roots == [certificate_der(ca[0])]
