import { withBasePath } from "@/lib/config";

// Redirección relativa (T-240): tras el proxy, `request.url` es el host interno
// del contenedor, así que no se usa para construir la URL de destino.
export function GET(): Response {
  const home = withBasePath("") || "/";
  return new Response(null, { status: 301, headers: { Location: home } });
}
