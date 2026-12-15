FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g wrangler@4
ENV WRANGLER_SEND_METRICS=false
WORKDIR /worker
COPY gateway.js wrangler.jsonc ./
# D1 local y desechable: cada arranque empieza con la base vacía.
CMD ["wrangler", "dev", "--local", "--ip", "0.0.0.0", "--port", "8787", "--persist-to", "/tmp/d1"]
