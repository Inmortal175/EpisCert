"""Contrato de `deploy/instalar.sh`: despliegue con imágenes precompiladas (T-264).

La carpeta `deploy/` está fuera de `backend/`: hay que montarla y definir
`DEPLOY_DIR`. Sin ella las pruebas se omiten.
"""
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

DEPLOY_DIR = Path(os.environ.get("DEPLOY_DIR", Path(__file__).parents[3] / "deploy"))
SCRIPT = DEPLOY_DIR / "instalar.sh"

pytestmark = [
    pytest.mark.rnf("RNF-35"),
    pytest.mark.skipif(not (DEPLOY_DIR / "nginx").is_dir(), reason="deploy/ no está montado"),
]

ENV_EXAMPLE = """\
APP_BASE_PATH=/cert
EDGE_NETWORK=cert_edge
MAX_UPLOAD_SIZE=20m
SECRET_KEY=CAMBIAR
JWT_SIGNING_KEY=CAMBIAR
DJANGO_FERNET_KEY=CAMBIAR
WEB_CONCURRENCY=CAMBIAR
POSTGRES_DB=CAMBIAR
POSTGRES_USER=CAMBIAR
POSTGRES_PASSWORD=CAMBIAR
EMAIL_HOST=CAMBIAR
EMAIL_PORT=CAMBIAR
"""

# Sustituto de `docker`: registra cada llamada y simula el nginx público.
FAKE_DOCKER = """\
#!/usr/bin/env bash
echo "$*" >> "$FAKE_LOG"
case "$*" in
  inspect*) echo "$FAKE_EDGE_CONF" ;;
  *"nginx -t"*) exit "${FAKE_NGINX_T:-0}" ;;
esac
"""

ORIGINAL_CONF = "location / {\n    return 200;\n}\n"


@pytest.fixture
def package(tmp_path):
    root = tmp_path / "paquete"
    (root / "deploy").mkdir(parents=True)
    shutil.copy(SCRIPT, root / "deploy" / "instalar.sh")
    (root / ".env.prod.example").write_text(ENV_EXAMPLE)
    (root / "docker-compose.prod.yml").write_text("services: {}\n")

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "docker"
    fake.write_text(FAKE_DOCKER)
    fake.chmod(0o755)

    conf = tmp_path / "cuerpo.conf"
    conf.write_text(ORIGINAL_CONF)
    return {"root": root, "log": tmp_path / "docker.log", "conf": conf, "bin": bin_dir}


def run(package, command, **extra):
    env = {
        "PATH": f"{package['bin']}:/usr/bin:/bin",
        "FAKE_LOG": str(package["log"]),
        "FAKE_EDGE_CONF": str(package["conf"]),
        **extra,
    }
    return subprocess.run(
        ["bash", str(package["root"] / "deploy" / "instalar.sh"), command],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def read_env(package):
    lines = (package["root"] / ".env.prod").read_text().splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


def test_env_new_install_generates_every_value(package):
    result = run(package, "env")

    assert result.returncode == 0, result.stderr
    values = read_env(package)
    assert "CAMBIAR" not in values.values()
    assert len(values["SECRET_KEY"]) >= 64
    assert len(values["JWT_SIGNING_KEY"]) >= 64
    assert values["SECRET_KEY"] != values["JWT_SIGNING_KEY"]
    assert len(values["POSTGRES_PASSWORD"]) >= 32
    assert values["POSTGRES_PASSWORD"].isalnum()
    assert int(values["WEB_CONCURRENCY"]) >= 3
    Fernet(values["DJANGO_FERNET_KEY"].encode())
    mode = stat.S_IMODE((package["root"] / ".env.prod").stat().st_mode)
    assert mode == 0o600


def test_env_output_never_shows_secrets(package):
    result = run(package, "env")

    values = read_env(package)
    for name in ("SECRET_KEY", "JWT_SIGNING_KEY", "DJANGO_FERNET_KEY", "POSTGRES_PASSWORD"):
        assert values[name] not in result.stdout + result.stderr


def test_env_smtp_from_environment_is_respected(package):
    run(package, "env", EMAIL_HOST="correo.example.org", EMAIL_PORT="2525")

    values = read_env(package)
    assert values["EMAIL_HOST"] == "correo.example.org"
    assert values["EMAIL_PORT"] == "2525"


def test_env_existing_file_is_not_overwritten(package):
    run(package, "env")
    first = (package["root"] / ".env.prod").read_text()

    result = run(package, "env")

    assert result.returncode == 0
    assert (package["root"] / ".env.prod").read_text() == first


def test_up_with_image_archive_loads_and_starts_without_build(package):
    (package["root"] / "cert_images.tar").write_bytes(b"tar")
    run(package, "env")

    result = run(package, "up")

    assert result.returncode == 0, result.stderr
    calls = package["log"].read_text()
    assert "load -i" in calls
    assert "run --rm migrate" in calls
    assert "up -d --no-build" in calls


def test_up_without_env_file_fails(package):
    result = run(package, "up")

    assert result.returncode != 0
    assert ".env.prod" in result.stderr


def test_edge_adds_location_once_and_reloads(package):
    run(package, "env")

    run(package, "edge")
    result = run(package, "edge")

    assert result.returncode == 0, result.stderr
    conf = package["conf"].read_text()
    assert conf.startswith(ORIGINAL_CONF)
    assert conf.count("location ~ ^/cert(/|$)") == 1
    assert "proxy_set_header X-Forwarded-Proto https;" in conf
    assert "proxy_set_header X-Forwarded-For $remote_addr;" in conf
    calls = package["log"].read_text()
    assert "network connect cert_edge simalab-api-nginx-1" in calls
    assert "nginx -s reload" in calls


def test_edge_invalid_config_restores_original(package):
    run(package, "env")

    result = run(package, "edge", FAKE_NGINX_T="1")

    assert result.returncode != 0
    assert package["conf"].read_text() == ORIGINAL_CONF
    assert "nginx -s reload" not in package["log"].read_text()
