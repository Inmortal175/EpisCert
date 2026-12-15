#!/bin/sh
# Despliega todo en Cloudflare desde el contenedor `cf` (`make cf-deploy`). Es idempotente: se puede repetir.
# Sin verificar contra una cuenta real: si un paso falla, el mensaje de wrangler dice cuál.
set -eu
cd /repo
OUT=deploy/cloudflare/out
BACKEND=deploy/cloudflare/backend
mkdir -p "$OUT"
: "${CLOUDFLARE_API_TOKEN:?falta CLOUDFLARE_API_TOKEN en .env.cloudflare}"
: "${CLOUDFLARE_ACCOUNT_ID:?falta CLOUDFLARE_ACCOUNT_ID en .env.cloudflare}"
: "${S3_ACCESS_KEY_ID:?falta S3_ACCESS_KEY_ID (token de API de R2)}"
: "${S3_SECRET_ACCESS_KEY:?falta S3_SECRET_ACCESS_KEY (token de API de R2)}"
step() { printf '\n== %s\n' "$1"; }
worker_url() { grep -o 'https://[A-Za-z0-9.-]*\.workers\.dev' | head -1; }

sh deploy/cloudflare/secrets.sh
. "$OUT/secrets.env"

step "Base D1"
cd "$BACKEND"
npm install --no-audit --no-fund >/dev/null
DB_ID=$(npx wrangler d1 list --json | jq -r '.[] | select(.name=="cert-ceis") | .uuid')
if [ -z "$DB_ID" ]; then
  npx wrangler d1 create cert-ceis >/dev/null
  DB_ID=$(npx wrangler d1 list --json | jq -r '.[] | select(.name=="cert-ceis") | .uuid')
fi
sed "s/REEMPLAZAR/$DB_ID/" wrangler.jsonc > wrangler.deploy.jsonc
cd /repo

TABLES=$(cd "$BACKEND" && npx wrangler d1 execute cert-ceis --remote --json \
  --command "SELECT COUNT(*) AS n FROM sqlite_master WHERE type='table'" | jq '.[0].results[0].n')
if [ "$TABLES" -le 1 ]; then
  step "Esquema y administrador"
  test -f "$OUT/schema.sql" || { echo "Falta $OUT/schema.sql: usa make cf-deploy"; exit 1; }
  (cd "$BACKEND" && npx wrangler d1 execute cert-ceis --remote --yes --file "../out/schema.sql")
else
  echo "La base ya tiene esquema ($TABLES tablas); no se toca."
fi

step "R2 y colas"
(cd "$BACKEND" && npx wrangler r2 bucket create cert-ceis-files 2>&1 | tail -1 || true)
(cd "$BACKEND" && npx wrangler queues create cert-issuance 2>&1 | tail -1 || true)
(cd "$BACKEND" && npx wrangler queues create cert-issuance-dlq 2>&1 | tail -1 || true)
QUEUE_ID=$(curl -fsS -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/queues" \
  | jq -r '.result[] | select(.queue_name=="cert-issuance") | .queue_id')

step "Backend (Containers): construye la imagen y la sube"
secrets_json() {
  jq -n --arg SECRET_KEY "$SECRET_KEY" --arg JWT_SIGNING_KEY "$JWT_SIGNING_KEY" \
    --arg DJANGO_FERNET_KEY "$DJANGO_FERNET_KEY" --arg EDGE_SECRET "$EDGE_SECRET" \
    --arg QUEUE_SECRET "$QUEUE_SECRET" --arg CF_ACCOUNT_ID "$CLOUDFLARE_ACCOUNT_ID" \
    --arg CF_QUEUE_ID "$QUEUE_ID" --arg CF_QUEUES_API_TOKEN "$CLOUDFLARE_API_TOKEN" \
    --arg S3_BUCKET "cert-ceis-files" \
    --arg S3_ENDPOINT_URL "https://$CLOUDFLARE_ACCOUNT_ID.r2.cloudflarestorage.com" \
    --arg S3_ACCESS_KEY_ID "$S3_ACCESS_KEY_ID" --arg S3_SECRET_ACCESS_KEY "$S3_SECRET_ACCESS_KEY" \
    --arg ALLOWED_HOSTS "$1" --arg CSRF_TRUSTED_ORIGINS "$2" --arg CORS_ALLOWED_ORIGINS "$2" \
    --arg PUBLIC_BASE_URL "$2" '$ARGS.named'
}
BACKEND_URL=$(cd "$BACKEND" && npx wrangler deploy -c wrangler.deploy.jsonc 2>&1 | tee /dev/stderr | worker_url)
BACKEND_HOST=${BACKEND_URL#https://}

step "Frontend (Workers)"
cd /repo/frontend
npm ci --no-audit --no-fund >/dev/null
BACKEND_URL="$BACKEND_URL" APP_BASE_PATH= npm run cf:build
FRONT_URL=$(npx wrangler deploy 2>&1 | tee /dev/stderr | worker_url)
FRONT_HOST=${FRONT_URL#https://}
printf '%s' "$BACKEND_URL" | npx wrangler secret put BACKEND_URL
printf '%s' "$EDGE_SECRET" | npx wrangler secret put EDGE_SECRET

step "Backend: direcciones públicas"
cd "/repo/$BACKEND"
secrets_json "$BACKEND_HOST,$FRONT_HOST" "$FRONT_URL" > ../out/backend-secrets.json
npx wrangler secret bulk ../out/backend-secrets.json -c wrangler.deploy.jsonc

step "Consumidor de la cola"
cd /repo/frontend
for name in BACKEND_URL QUEUE_SECRET EDGE_SECRET; do
  eval "value=\${$name}"
  printf '%s' "$value" | npx wrangler secret put "$name" -c workers/wrangler.issuance-consumer.jsonc
done
npx wrangler deploy -c workers/wrangler.issuance-consumer.jsonc

printf '\nListo.\n  Aplicación: %s\n  Usuario: admin   Contraseña: está en %s/secrets.env (ADMIN_PASSWORD)\n' "$FRONT_URL" "$OUT"
