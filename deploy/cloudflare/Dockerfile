# Contenedor «desplegador»: wrangler y el cliente de Docker, para no instalar nada en el equipo.
# El daemon de Docker es el del equipo (socket montado); wrangler lo usa para construir la imagen.
FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates docker.io jq curl openssl \
    && rm -rf /var/lib/apt/lists/*
ENV WRANGLER_SEND_METRICS=false
WORKDIR /repo
