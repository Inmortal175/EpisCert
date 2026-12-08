import { afterEach, describe, expect, it, vi } from "vitest";

import { GET } from "@/app/verify/route";

describe("GET /verify", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("redirige permanentemente (301) a la home", () => {
    const response = GET();
    expect(response.status).toBe(301);
    expect(response.headers.get("location")).toBe("/");
  });

  // T-240: tras un proxy, `request.url` es la dirección interna del contenedor
  // (http://0.0.0.0:3000); la redirección debe ser relativa y llevar el base path.
  it("redirige a la home bajo el base path sin exponer el host interno", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    const response = GET();
    expect(response.status).toBe(301);
    expect(response.headers.get("location")).toBe("/cert");
  });
});
