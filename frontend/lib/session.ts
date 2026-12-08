/**
 * Renovación de la sesión del panel (RN-19.11).
 *
 * El access dura 30 min; el refresh (cookie httpOnly) lo renueva mientras la
 * sesión siga viva. Un refresh usado dos veces se interpreta como robo y cierra
 * la sesión, así que las renovaciones nunca se solapan: una promesa compartida
 * por pestaña y un Web Lock entre pestañas.
 */
import { apiBaseUrl } from "@/lib/config";

export type Fetch = (
  input: RequestInfo | URL,
  init?: RequestInit,
) => Promise<Response>;

const LOCK_NAME = "cert-auth-refresh";
const AUTH_ACTIONS = /\/auth\/(login|refresh|logout)$/;

let pending: Promise<boolean> | null = null;

async function renew(baseFetch: Fetch): Promise<boolean> {
  try {
    const response = await baseFetch(`${apiBaseUrl()}/auth/refresh`, {
      method: "POST",
      credentials: "include",
    });
    return response.ok;
  } catch {
    return false; // sin red: se reintentará en la próxima petición
  }
}

export function refreshSession(baseFetch: Fetch = fetch): Promise<boolean> {
  if (!pending) {
    const locks = typeof navigator === "undefined" ? undefined : navigator.locks;
    const task = () => renew(baseFetch);
    pending = (
      locks ? locks.request(LOCK_NAME, task).then((renewed) => renewed) : task()
    ).finally(() => {
      pending = null;
    });
  }
  return pending;
}

/** `fetch` que, ante un 401, renueva la sesión y repite la petición una vez. */
export async function fetchWithSession(
  input: RequestInfo | URL,
  init?: RequestInit,
  baseFetch: Fetch = fetch,
): Promise<Response> {
  // El cuerpo de un Request solo se lee una vez: se clona antes de enviarlo.
  const retry = input instanceof Request ? input.clone() : input;
  const send = (target: RequestInfo | URL) =>
    init === undefined ? baseFetch(target) : baseFetch(target, init);

  const response = await send(input);
  const url = input instanceof Request ? input.url : String(input);
  if (response.status !== 401 || AUTH_ACTIONS.test(url)) {
    return response;
  }
  return (await refreshSession(baseFetch)) ? send(retry) : response;
}
