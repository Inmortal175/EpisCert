import createClient, {
  type ClientOptions,
  type Middleware,
} from "openapi-fetch";

import { apiBaseUrl } from "@/lib/config";
import { fetchWithSession, type Fetch } from "@/lib/session";
import type { components, paths } from "@/lib/types";

export type ProblemDetails = components["schemas"]["Problem"];
export type AuthUser = components["schemas"]["User"];

/**
 * Error normalizado de la API.
 *
 * - `problem`: cuerpo RFC 7807 (`application/problem+json`) si vino.
 * - `retryAfter`: segundos del header `Retry-After` (throttling 429).
 */
export class ApiError extends Error {
  readonly status: number;
  readonly problem: ProblemDetails | null;
  readonly retryAfter: number | null;

  constructor(
    status: number,
    problem: ProblemDetails | null,
    retryAfter: number | null = null,
  ) {
    super(problem?.detail ?? problem?.title ?? `Error ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.problem = problem;
    this.retryAfter = retryAfter;
  }

  get code(): string | undefined {
    return this.problem?.code;
  }
}

type UnauthorizedHandler = () => void;

let unauthorizedHandler: UnauthorizedHandler | null = null;

/**
 * Registra el callback que se dispara ante cualquier respuesta 401.
 * El `AuthProvider` lo usa para limpiar la sesión; el guard del layout
 * redirige a `/login` al quedar `user === null`.
 */
export function setUnauthorizedHandler(
  handler: UnauthorizedHandler | null,
): void {
  unauthorizedHandler = handler;
}

export function parseRetryAfter(response: Response): number | null {
  const raw = response.headers.get("Retry-After");
  if (!raw) {
    return null;
  }
  const seconds = Number.parseInt(raw, 10);
  return Number.isFinite(seconds) ? seconds : null;
}

async function parseProblem(
  response: Response,
): Promise<ProblemDetails | null> {
  const contentType = response.headers.get("Content-Type") ?? "";
  if (!contentType.includes("json")) {
    return null;
  }
  try {
    const body: unknown = await response.clone().json();
    if (body !== null && typeof body === "object" && "title" in body) {
      return body as ProblemDetails;
    }
    return null;
  } catch {
    return null;
  }
}

const problemMiddleware: Middleware = {
  // openapi-fetch ya fija `Content-Type: application/json` en cuerpos JSON y lo
  // omite en `FormData` (multipart), por lo que NO lo tocamos aquí: pisarlo
  // rompería el boundary de los uploads.
  async onResponse({ response }) {
    if (response.ok) {
      return response;
    }

    const problem = await parseProblem(response);
    const retryAfter = parseRetryAfter(response);

    if (response.status === 401) {
      unauthorizedHandler?.();
    }

    throw new ApiError(response.status, problem, retryAfter);
  },
};

/**
 * Construye un cliente tipado desde `lib/types.d.ts`.
 *
 * - `credentials: "include"`: envía/recibe las cookies httpOnly.
 * - Lanza `ApiError` en cualquier respuesta no-2xx.
 */
export interface ApiClientOptions {
  fetch?: ClientOptions["fetch"];
  baseUrl?: string;
}

export function createApiClient(options: ApiClientOptions = {}) {
  const client = createClient<paths>({
    baseUrl: options.baseUrl ?? apiBaseUrl(),
    credentials: "include",
    headers: { Accept: "application/json" },
    // Ante un 401 renueva la sesión y reintenta (RN-19.11).
    fetch: (request: Request) =>
      fetchWithSession(request, undefined, options.fetch as Fetch | undefined),
  });
  client.use(problemMiddleware);
  return client;
}

export const apiClient = createApiClient();
