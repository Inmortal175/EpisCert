import pytest


@pytest.mark.rnf("RNF-30")
def test_health_probe_answers_without_credentials(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.rnf("RNF-30")
def test_health_probe_stays_open_when_edge_secret_is_set(client, settings):
    settings.EDGE_SECRET = "s" * 40
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/public/theme-settings").status_code == 403
