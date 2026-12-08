/**
 * Lecturas públicas desde el servidor de Next (RN-25.21).
 *
 * En el servidor no hay origen: se llama a `BACKEND_URL` y se reenvía el host
 * público para que Django valide `ALLOWED_HOSTS`. Cualquier fallo devuelve
 * `null` y quien llama usa su valor por defecto.
 */
const TIMEOUT_MS = 300;

export async function fetchPublicFromServer(
  path: `/public/${string}`,
  publicHost: string | null,
): Promise<unknown> {
  const backendUrl = process.env.BACKEND_URL?.replace(/\/$/, "");
  if (!backendUrl) {
    return null;
  }
  const headers: Record<string, string> = { "X-Forwarded-Proto": "https" };
  if (publicHost) {
    headers["X-Forwarded-Host"] = publicHost;
  }
  try {
    const response = await fetch(`${backendUrl}/api/v1${path}`, {
      headers,
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    return response.ok ? await response.json() : null;
  } catch {
    // Esperado sin backend (build, red lenta): se usa el valor por defecto.
    return null;
  }
}
