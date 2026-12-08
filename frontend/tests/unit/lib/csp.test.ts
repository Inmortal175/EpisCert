import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import { contentSecurityPolicy } from "@/lib/csp";
import { middleware } from "@/middleware";

function directives(policy: string): Record<string, string> {
  return Object.fromEntries(
    policy.split("; ").map((part) => {
      const [name, ...values] = part.split(" ");
      return [name, values.join(" ")];
    }),
  );
}

// RNF-35 / T-258
describe("contentSecurityPolicy", () => {
  it("restricts_scripts_to_nonce_without_unsafe_sources_in_production", () => {
    const policy = directives(contentSecurityPolicy("abc", true));

    expect(policy["script-src"]).toBe("'self' 'nonce-abc' 'strict-dynamic'");
    expect(policy["default-src"]).toBe("'self'");
    expect(policy["object-src"]).toBe("'none'");
    expect(policy["frame-ancestors"]).toBe("'none'");
    expect(policy["base-uri"]).toBe("'self'");
    expect(policy["form-action"]).toBe("'self'");
  });

  it("allows_eval_only_in_development", () => {
    expect(contentSecurityPolicy("abc", false)).toContain("'unsafe-eval'");
    expect(contentSecurityPolicy("abc", true)).not.toContain("'unsafe-eval'");
  });
});

describe("middleware", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("sends_a_different_nonce_on_each_response", () => {
    const request = () => new NextRequest("http://localhost:3000/");
    const first = middleware(request()).headers.get("Content-Security-Policy");
    const second = middleware(request()).headers.get("Content-Security-Policy");

    expect(first).toMatch(/'nonce-[A-Za-z0-9+/=]{20,}'/);
    expect(first).not.toBe(second);
  });
});
