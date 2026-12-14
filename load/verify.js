// Prueba de carga con k6 (RNF-08). Mide la verificación pública y la sonda de vida.
//   make load-test BASE_URL=https://staging.tu-dominio.pe/cert PROFILE=smoke|load|peak
// Úsala contra STAGING, nunca contra producción. Ver docs/deploy/cloudflare.md.
import http from "k6/http";
import { check, sleep } from "k6";

const BASE = (__ENV.BASE_URL || "http://host.docker.internal:8000").replace(/\/$/, "");
const API = `${BASE}/api/v1`;
// Cabecera opcional para que una regla de WAF deje pasar a k6 (staging).
const LOAD_KEY = __ENV.LOAD_TEST_KEY || "";
// DNI y token reales del staging (si no, la verificación responde "sin resultados").
const DNIS = (__ENV.DNIS || "12345678,87654321,45678912").split(",");
const TOKEN = __ENV.TOKEN || "";

const PROFILES = {
  smoke: [{ duration: "20s", target: 5 }],
  load: [
    { duration: "1m", target: 100 },
    { duration: "3m", target: 300 },
    { duration: "1m", target: 0 },
  ],
  peak: [
    { duration: "1m", target: 200 },
    { duration: "2m", target: 500 },
    { duration: "3m", target: 1000 },
    { duration: "1m", target: 0 },
  ],
};

export const options = {
  stages: PROFILES[__ENV.PROFILE || "smoke"],
  thresholds: {
    // 429 (límite por IP) no cuenta como fallo del sistema: se mide aparte.
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<1500"],
    "http_req_duration{endpoint:health}": ["p(95)<500"],
    checks: ["rate>0.99"],
  },
};

const params = (endpoint) => ({
  headers: LOAD_KEY ? { "X-Load-Test": LOAD_KEY } : {},
  tags: { endpoint },
  // Respuestas esperadas: ok, no encontrado y límite de tasa.
  responseCallback: http.expectedStatuses(200, 404, 429),
});

export default function () {
  const health = http.get(`${API}/health`, params("health"));
  check(health, { "health 200": (r) => r.status === 200 });

  const dni = DNIS[Math.floor(Math.random() * DNIS.length)];
  const byDni = http.get(`${API}/public/verify?dni=${dni}`, params("verify_dni"));
  check(byDni, { "verify dni responde": (r) => [200, 404, 429].includes(r.status) });

  if (TOKEN) {
    const byToken = http.get(`${API}/public/verify/${TOKEN}`, params("verify_token"));
    check(byToken, { "verify token responde": (r) => [200, 404, 429].includes(r.status) });
  }
  sleep(1 + Math.random());
}
