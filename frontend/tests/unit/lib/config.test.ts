import { afterEach, describe, expect, it, vi } from "vitest";

import { apiBaseUrl } from "@/lib/config";

describe("apiBaseUrl", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("returns_configured_base_without_trailing_slash_when_env_set", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1/");
    expect(apiBaseUrl()).toBe("/cert/api/v1");
  });

  it("throws_explicit_error_when_env_missing", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "");
    expect(() => apiBaseUrl()).toThrow("NEXT_PUBLIC_API_URL no está configurada");
  });
});
