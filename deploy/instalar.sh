#!/usr/bin/env bash
# Instalación manual en el servidor con imágenes precompiladas (T-264).
# Uso: bash deploy/instalar.sh <env|up|admin|edge|status|todo>
# Guía: docs/deploy/produccion.md
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT/.env.prod"
IMAGES="$ROOT/cert_images.tar"

# Nginx público que ya atiende el dominio.
EDGE_CONTAINER="${EDGE_CONTAINER:-simalab-api-nginx-1}"
EDGE_CONF_DEST="${EDGE_CONF_DEST:-/etc/nginx/cuerpo_simalab.conf}"
PUBLIC_DOMAIN="${PUBLIC_DOMAIN:-simalab.unsch.edu.pe}"
MARK_BEGIN="# >>> cert_ceis >>>"
MARK_END="# <<< cert_ceis <<<"

info() { printf '==> %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

compose() {
    docker compose --env-file "$ENV_FILE" -f "$ROOT/docker-compose.prod.yml" "$@"
}

require_env() {
    [ -f "$ENV_FILE" ] || die "Falta .env.prod. Ejecuta primero: bash deploy/instalar.sh env"
}

env_value() {
    grep -E "^$1=" "$ENV_FILE" | head -n1 | cut -d= -f2-
}

# Bytes aleatorios en base64 apto para URL (no necesita openssl ni python).
random_b64() {
    head -c "$1" /dev/urandom | base64 | tr -d '\n' | tr '+/' '-_'
}

random_hex() {
    head -c "$1" /dev/urandom | od -An -tx1 | tr -d ' \n'
}

set_value() {
    # Los valores van por entorno para que awk no interprete barras invertidas.
    KEY="$1" VALUE="$2" awk '
        index($0, ENVIRON["KEY"] "=") == 1 { print ENVIRON["KEY"] "=" ENVIRON["VALUE"]; next }
        { print }
    ' "$ENV_FILE.tmp" > "$ENV_FILE.new"
    mv "$ENV_FILE.new" "$ENV_FILE.tmp"
}

cmd_env() {
    if [ -f "$ENV_FILE" ]; then
        info ".env.prod ya existe: no se modifica (cambiar las claves dejaría ilegibles datos cifrados)."
        return 0
    fi
    [ -f "$ROOT/.env.prod.example" ] || die "Falta .env.prod.example"

    umask 077
    cp "$ROOT/.env.prod.example" "$ENV_FILE.tmp"
    set_value SECRET_KEY "$(random_b64 64)"
    set_value JWT_SIGNING_KEY "$(random_b64 64)"
    set_value DJANGO_FERNET_KEY "$(random_b64 32)"
    set_value POSTGRES_DB "${POSTGRES_DB:-cert}"
    set_value POSTGRES_USER "${POSTGRES_USER:-cert}"
    set_value POSTGRES_PASSWORD "$(random_hex 24)"
    set_value WEB_CONCURRENCY "${WEB_CONCURRENCY:-$(( $(nproc) * 2 + 1 ))}"
    set_value EMAIL_HOST "${EMAIL_HOST:-smtp.gmail.com}"
    set_value EMAIL_PORT "${EMAIL_PORT:-587}"

    if grep -qE '^[A-Z_]+=CAMBIAR' "$ENV_FILE.tmp"; then
        rm -f "$ENV_FILE.tmp"
        die ".env.prod.example tiene variables CAMBIAR que este script no conoce"
    fi
    chmod 600 "$ENV_FILE.tmp"
    mv "$ENV_FILE.tmp" "$ENV_FILE"
    info "Creado $ENV_FILE (permisos 600). Guarda una copia en un lugar seguro."
}

cmd_up() {
    require_env
    if [ -f "$IMAGES" ]; then
        info "Cargando imágenes"
        docker load -i "$IMAGES"
    fi
    local network
    network="$(env_value EDGE_NETWORK)"
    docker network inspect "$network" >/dev/null 2>&1 || docker network create "$network"
    info "Aplicando migraciones"
    compose run --rm migrate
    info "Arrancando servicios"
    compose up -d --no-build postgres redis backend worker frontend nginx
}

cmd_admin() {
    require_env
    info "Crear usuario administrador"
    compose exec backend python manage.py createsuperuser
}

edge_block() {
    local base_path="$1" max_upload="$2"
    cat <<EOF

$MARK_BEGIN
# Generador de certificados. Regex para no capturar rutas como /certificados.
location ~ ^${base_path}(/|\$) {
    resolver 127.0.0.11 valid=10s ipv6=off;
    set \$cert_upstream http://cert_nginx:8080;
    proxy_pass \$cert_upstream;

    client_max_body_size ${max_upload};
    proxy_read_timeout 120s;
    proxy_send_timeout 120s;

    # El proxy de la UNSCH termina TLS y reenvía por HTTP: se declara https.
    proxy_set_header Host $PUBLIC_DOMAIN;
    proxy_set_header X-Forwarded-Host $PUBLIC_DOMAIN;
    proxy_set_header X-Forwarded-Proto https;
    proxy_set_header X-Forwarded-For \$remote_addr;
    proxy_set_header X-Real-IP \$remote_addr;
}
$MARK_END
EOF
}

cmd_edge() {
    require_env
    local network conf base_path max_upload backup
    network="$(env_value EDGE_NETWORK)"
    base_path="$(env_value APP_BASE_PATH)"
    max_upload="$(env_value MAX_UPLOAD_SIZE)"

    conf="$(docker inspect "$EDGE_CONTAINER" --format \
        "{{range .Mounts}}{{if eq .Destination \"$EDGE_CONF_DEST\"}}{{.Source}}{{end}}{{end}}")"
    [ -f "$conf" ] || die "No se encontró el archivo montado en $EDGE_CONF_DEST de $EDGE_CONTAINER"

    # Falla sin error si ya estaba conectado.
    docker network connect "$network" "$EDGE_CONTAINER" 2>/dev/null \
        || info "$EDGE_CONTAINER ya estaba en la red $network"

    backup="$conf.bak-$(date +%Y%m%d-%H%M%S)"
    if grep -qF "$MARK_BEGIN" "$conf"; then
        info "El bloque ya está en $conf"
        backup=""
    else
        cp -p "$conf" "$backup"
        # Se añade con >> porque el archivo está montado: reemplazarlo cambia el inode.
        edge_block "$base_path" "${max_upload:-20m}" >> "$conf"
    fi

    if ! docker exec "$EDGE_CONTAINER" nginx -t; then
        if [ -n "$backup" ]; then
            cat "$backup" > "$conf"
            die "nginx rechazó la configuración; se restauró el archivo original"
        fi
        die "nginx rechazó la configuración actual"
    fi
    docker exec "$EDGE_CONTAINER" nginx -s reload
    info "Publicado en https://$PUBLIC_DOMAIN$base_path"
    [ -z "$backup" ] || info "Copia previa: $backup"
}

cmd_status() {
    require_env
    compose ps
    docker logs cert_worker --tail 20
}

usage() {
    cat <<EOF
Uso: bash deploy/instalar.sh <comando>
  env     Genera .env.prod con secretos nuevos (no sobrescribe)
  up      Carga imágenes, migra y arranca
  admin   Crea el usuario administrador
  edge    Publica la app en el nginx existente ($EDGE_CONTAINER)
  status  Estado de los contenedores y logs del worker
  todo    env + up + admin + edge
EOF
}

case "${1:-}" in
    env) cmd_env ;;
    up) cmd_up ;;
    admin) cmd_admin ;;
    edge) cmd_edge ;;
    status) cmd_status ;;
    todo) cmd_env; cmd_up; cmd_admin; cmd_edge ;;
    *) usage; exit 2 ;;
esac
