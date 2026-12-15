#!/bin/sh
# Crea, una sola vez, los secretos propios del despliegue en deploy/cloudflare/out/secrets.env.
set -eu
OUT=/repo/deploy/cloudflare/out
mkdir -p "$OUT"
[ -f "$OUT/secrets.env" ] && exit 0
{
  for name in SECRET_KEY JWT_SIGNING_KEY EDGE_SECRET QUEUE_SECRET; do
    echo "$name=$(openssl rand -base64 48 | tr -d '/+=\n')"
  done
  echo "DJANGO_FERNET_KEY=$(openssl rand -base64 32 | tr '+/' '-_')"
  echo "ADMIN_PASSWORD=$(openssl rand -base64 18 | tr -d '/+=\n')"
} > "$OUT/secrets.env"
