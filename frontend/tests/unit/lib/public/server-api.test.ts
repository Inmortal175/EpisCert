import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchPublicFromServer } from "@/lib/public/server-api";

// RN-25.21: el servidor de Next no puede usar rutas relativas.
describe("fetchPublicFromServer", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it("calls_internal_backend_url_with_public_host", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend:8000/");
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ entity_name: "Colegio X" })),
    );
    vi.stubGlobal("fetch", fetchMock);

    const data = await fetchPublicFromServer(
      "/public/institution-settings",
      "certs.example.org",
    );

    expect(data).toEqual({ entity_name: "Colegio X" });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://backend:8000/api/v1/public/institution-settings");
    expect(init.headers).toEqual({
      "X-Forwarded-Host": "certs.example.org",
      "X-Forwarded-Proto": "https",
    });
    expect(init.signal).toBeInstanceOf(AbortSignal);
  });

  it.each([
    ["network_error", () => Promise.reject(new Error("offline"))],
    ["error_status", () => Promise.resolve(new Response("x", { status: 500 }))],
  ])("returns_null_on_%s", async (_name, response) => {
    vi.stubEnv("BACKEND_URL", "http://backend:8000");
    vi.stubGlobal("fetch", vi.fn(response));

    expect(await fetchPublicFromServer("/public/theme-settings", null)).toBeNull();
  });

  it("returns_null_without_backend_url", async () => {
    vi.stubEnv("BACKEND_URL", "");
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    expect(await fetchPublicFromServer("/public/theme-settings", null)).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
