import { describe, expect, it } from "vitest";

import { securityHeaders } from "@/lib/security-headers";

// RNF-35 / T-239: cabeceras de seguridad para las páginas que sirve Next.js.
function asMap(isProduction: boolean): Record<string, string> {
  return Object.fromEntries(securityHeaders(isProduction).map((h) => [h.key, h.value]));
}

describe("securityHeaders", () => {
  it("includes_nosniff_frame_deny_and_referrer_policy_always", () => {
    for (const isProduction of [true, false]) {
      const headers = asMap(isProduction);
      expect(headers["X-Content-Type-Options"]).toBe("nosniff");
      expect(headers["X-Frame-Options"]).toBe("DENY");
      expect(headers["Referrer-Policy"]).toBe("no-referrer");
    }
  });

  it("includes_hsts_only_in_production", () => {
    expect(asMap(true)["Strict-Transport-Security"]).toBe(
      "max-age=15552000; includeSubDomains; preload",
    );
    expect(asMap(false)["Strict-Transport-Security"]).toBeUndefined();
  });
});
