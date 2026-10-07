import { afterEach, describe, expect, it, vi, type Mock } from "vitest";

import {
  ApiError,
  createApiClient,
  parseRetryAfter,
  setUnauthorizedHandler,
} from "@/lib/api-client";

function jsonResponse(
  body: unknown,
  status: number,
  headers: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...headers },
  });
}

function problemResponse(
  body: Record<string, unknown>,
  status: number,
  headers: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/problem+json", ...headers },
  });
}

function createTestClient(fetchMock: Mock) {
  return createApiClient({
    fetch: fetchMock as unknown as (input: Request) => Promise<Response>,
    baseUrl: "http://localhost:3000/api/v1",
  });
}

afterEach(() => {
  setUnauthorizedHandler(null);
});

describe("apiClient", () => {
  it("envía las cookies con credentials: include", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ id: 1, username: "admin", email: "admin@example.com" }, 200),
    );
    const client = createTestClient(fetchMock);

    await client.GET("/auth/me");

    const request = fetchMock.mock.calls[0][0] as Request;
    expect(request.credentials).toBe("include");
  });

  it("marca Content-Type application/json en POST con body", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ access: "a", refresh: "r" }, 200));
    const client = createTestClient(fetchMock);

    await client.POST("/auth/login", {
      body: { username: "admin", password: "secreto" },
    });

    const request = fetchMock.mock.calls[0][0] as Request;
    expect(request.headers.get("Content-Type")).toBe("application/json");
  });

  it("parsea application/problem+json como ApiError RFC 7807", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      problemResponse(
        {
          type: "about:blank",
          title: "No autenticado",
          status: 401,
          code: "not_authenticated",
        },
        401,
      ),
    );
    const client = createTestClient(fetchMock);

    const error = await client.GET("/auth/me").catch((err: unknown) => err);

    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(401);
    expect((error as ApiError).code).toBe("not_authenticated");
  });

  it("propaga Retry-After en un 429", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      problemResponse(
        { title: "Too Many Requests", status: 429, code: "throttled" },
        429,
        { "Retry-After": "42" },
      ),
    );
    const client = createTestClient(fetchMock);

    const error = (await client
      .GET("/public/verify", { params: { query: { dni: "12345678" } } })
      .catch((err: unknown) => err)) as ApiError;

    expect(error).toBeInstanceOf(ApiError);
    expect(error.retryAfter).toBe(42);
  });

  it("dispara el handler de no-autorizado en 401", async () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        problemResponse({ title: "No autenticado", status: 401 }, 401),
      );
    const client = createTestClient(fetchMock);

    await client.GET("/auth/me").catch(() => undefined);

    expect(handler).toHaveBeenCalledTimes(1);
  });

  it("parseRetryAfter devuelve null sin header", () => {
    expect(parseRetryAfter(new Response(null, { status: 429 }))).toBeNull();
  });
});
