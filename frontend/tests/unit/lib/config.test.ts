import { afterEach, describe, expect, it, vi } from "vitest";

import { apiBaseUrl, withBasePath } from "@/lib/config";

// T-240: los assets de `public/` deben llevar el base path (p. ej. `/cert`).
describe("withBasePath", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("prefixes_base_path_when_app_served_under_subpath", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    expect(withBasePath("/pdf.worker.min.mjs")).toBe("/cert/pdf.worker.min.mjs");
  });

  it("returns_root_path_when_app_served_at_root", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/api/v1");
    expect(withBasePath("/logo.svg")).toBe("/logo.svg");
  });
});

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
