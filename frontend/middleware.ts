import { NextResponse, type NextRequest } from "next/server";

import { contentSecurityPolicy } from "@/lib/csp";
import { edgeRequestHeaders } from "@/lib/edge-headers";

// RNF-30: tras el Worker de Cloudflare el backend solo acepta peticiones con el
// secreto de borde y toma la IP real de `X-Client-IP`. Sin `EDGE_SECRET` (Docker
// con nginx) no hace nada y sigue el rewrite de `next.config.ts`.
function proxyToBackend(request: NextRequest): NextResponse | null {
  const secret = process.env.EDGE_SECRET;
  const backend = process.env.BACKEND_URL;
  if (!secret || !backend) {
    return null;
  }
  const target = new URL(
    `${backend.replace(/\/$/, "")}${request.nextUrl.pathname}${request.nextUrl.search}`,
  );
  return NextResponse.rewrite(target, {
    request: { headers: edgeRequestHeaders(request.headers, secret) },
  });
}

// RNF-35: un nonce por petición. Next lo lee de la cabecera de la petición y lo
// aplica a sus propios scripts.
export function middleware(request: NextRequest): NextResponse {
  if (request.nextUrl.pathname.startsWith("/api/v1/")) {
    return proxyToBackend(request) ?? NextResponse.next();
  }
  const nonce = btoa(crypto.randomUUID());
  const policy = contentSecurityPolicy(
    nonce,
    process.env.NODE_ENV === "production",
  );

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set("Content-Security-Policy", policy);
  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set("Content-Security-Policy", policy);
  return response;
}

export const config = {
  // Documentos (con CSP) y la API (reenvío con secreto de borde); no estáticos
  // ni archivos de `public/`.
  matcher: ["/api/v1/:path*", "/", "/((?!api|_next/static|_next/image|.*\\..*).*)"],
};
