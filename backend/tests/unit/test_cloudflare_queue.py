"""Adaptador de Cloudflare Queues y su configuración (RN-09.18, T-290)."""
import io
import json
from urllib.error import URLError

import pytest
from django.core.exceptions import ImproperlyConfigured

from apps.infrastructure.cloudflare_queue import CloudflareIssuanceQueue
from config.settings.managed import issuance_queue_settings

pytestmark = pytest.mark.rf("RF-09")

CLOUDFLARE = {
    "ISSUANCE_QUEUE": "cloudflare",
    "CF_ACCOUNT_ID": "acc",
    "CF_QUEUE_ID": "q1",
    "CF_QUEUES_API_TOKEN": "token",
    "QUEUE_SECRET": "s" * 32,
}


class FakeOpener:
    def __init__(self, payload=b'{"success": true}', error=None):
        self.payload, self.error, self.requests = payload, error, []

    def __call__(self, request, timeout):
        self.requests.append((request, timeout))
        if self.error:
            raise self.error
        return io.BytesIO(self.payload)


def _queue(opener):
    return CloudflareIssuanceQueue("acc", "q1", "token", opener=opener)


def test_enqueue_publishes_only_the_enrollment_id_to_the_queue():
    opener = FakeOpener()

    _queue(opener).enqueue("abc")

    request, timeout = opener.requests[0]
    assert request.full_url == (
        "https://api.cloudflare.com/client/v4/accounts/acc/queues/q1/messages"
    )
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer token"
    assert json.loads(request.data) == {"body": {"enrollment_id": "abc"}}
    assert timeout > 0


@pytest.mark.parametrize(
    "opener",
    [
        FakeOpener(payload=b'{"success": false}'),
        FakeOpener(payload=b"<html>"),
        FakeOpener(error=URLError("down")),
    ],
)
def test_enqueue_when_cloudflare_does_not_accept_raises_os_error(opener):
    with pytest.raises(OSError):
        _queue(opener).enqueue("abc")


def test_queue_defaults_to_celery_without_secret():
    config = issuance_queue_settings({})

    assert config["ISSUANCE_QUEUE"] == "celery"
    assert config["QUEUE_SECRET"] == ""


def test_queue_cloudflare_reads_its_variables():
    config = issuance_queue_settings(CLOUDFLARE)

    assert config["CF_QUEUE_ID"] == "q1"
    assert config["QUEUE_SECRET"] == "s" * 32


@pytest.mark.parametrize(
    "missing", ["CF_ACCOUNT_ID", "CF_QUEUE_ID", "CF_QUEUES_API_TOKEN", "QUEUE_SECRET"]
)
def test_queue_cloudflare_without_variable_refuses_to_start(missing):
    with pytest.raises(ImproperlyConfigured, match=missing):
        issuance_queue_settings({**CLOUDFLARE, missing: ""})


def test_queue_with_short_secret_refuses_to_start():
    with pytest.raises(ImproperlyConfigured, match="QUEUE_SECRET"):
        issuance_queue_settings({**CLOUDFLARE, "QUEUE_SECRET": "short"})


def test_queue_unknown_value_refuses_to_start():
    with pytest.raises(ImproperlyConfigured, match="ISSUANCE_QUEUE"):
        issuance_queue_settings({"ISSUANCE_QUEUE": "sqs"})
