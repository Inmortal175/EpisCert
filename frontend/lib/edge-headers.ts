// Cabeceras que el Worker añade al reenviar al backend (RNF-30).
// El backend confía en `X-Client-IP` solo si llega con el secreto de borde.
export function edgeRequestHeaders(incoming: Headers, secret: string): Headers {
  const out = new Headers(incoming);
  // Nada de lo que traiga el navegador se reenvía como identidad.
  out.delete("x-edge-secret");
  out.delete("x-client-ip");
  out.delete("x-forwarded-for");
  out.set("x-edge-secret", secret);
  const clientIp = incoming.get("cf-connecting-ip");
  if (clientIp) {
    out.set("x-client-ip", clientIp);
  }
  return out;
}
