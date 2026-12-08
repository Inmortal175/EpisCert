// Cabeceras de seguridad para las páginas que sirve Next.js (RNF-35, T-239).
// Django solo cubre /api; el HTML no pasa por él.
export interface SecurityHeader {
  key: string;
  value: string;
}

export function securityHeaders(isProduction: boolean): SecurityHeader[] {
  const headers: SecurityHeader[] = [
    { key: "X-Content-Type-Options", value: "nosniff" },
    { key: "X-Frame-Options", value: "DENY" },
    { key: "Referrer-Policy", value: "no-referrer" },
  ];
  // HSTS solo en producción: en dev (http://localhost) fijaría HTTPS en el navegador.
  if (isProduction) {
    headers.push({
      key: "Strict-Transport-Security",
      value: "max-age=15552000; includeSubDomains; preload",
    });
  }
  return headers;
}
