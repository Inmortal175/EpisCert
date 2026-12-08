import { NextResponse, type NextRequest } from "next/server";

import { contentSecurityPolicy } from "@/lib/csp";

// RNF-35: un nonce por petición. Next lo lee de la cabecera de la petición y lo
// aplica a sus propios scripts.
export function middleware(request: NextRequest): NextResponse {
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
  // Solo documentos: ni API, ni estáticos, ni archivos de `public/`.
  matcher: ["/", "/((?!api|_next/static|_next/image|.*\..*).*)"],
};
