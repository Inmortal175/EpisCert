// Content-Security-Policy de las páginas que sirve Next.js (RNF-35).
export function contentSecurityPolicy(
  nonce: string,
  isProduction: boolean,
): string {
  const scripts = ["'self'", `'nonce-${nonce}'`, "'strict-dynamic'"];
  // React Refresh necesita eval solo en desarrollo.
  if (!isProduction) {
    scripts.push("'unsafe-eval'");
  }
  return [
    "default-src 'self'",
    `script-src ${scripts.join(" ")}`,
    // El tema dinámico y el editor usan estilos en línea.
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self' data:",
    "connect-src 'self'",
    // Worker de pdf.js.
    "worker-src 'self' blob:",
    "frame-src 'self' blob:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}
