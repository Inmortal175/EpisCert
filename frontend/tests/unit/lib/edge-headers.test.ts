import { describe, expect, it } from "vitest";

import { edgeRequestHeaders } from "@/lib/edge-headers";

describe("edgeRequestHeaders", () => {
  it("adds the shared secret and the real client IP from Cloudflare", () => {
    const incoming = new Headers({ "cf-connecting-ip": "203.0.113.9", accept: "application/json" });
    const out = edgeRequestHeaders(incoming, "s3cret");
    expect(out.get("x-edge-secret")).toBe("s3cret");
    expect(out.get("x-client-ip")).toBe("203.0.113.9");
    expect(out.get("accept")).toBe("application/json");
  });

  it("discards a secret or IP forged by the browser", () => {
    const incoming = new Headers({
      "x-edge-secret": "forjado",
      "x-client-ip": "10.6.6.6",
      "cf-connecting-ip": "203.0.113.9",
    });
    const out = edgeRequestHeaders(incoming, "s3cret");
    expect(out.get("x-edge-secret")).toBe("s3cret");
    expect(out.get("x-client-ip")).toBe("203.0.113.9");
  });

  it("sends no client IP when Cloudflare did not provide one", () => {
    const incoming = new Headers({ "x-client-ip": "10.6.6.6", "x-forwarded-for": "10.6.6.6" });
    const out = edgeRequestHeaders(incoming, "s3cret");
    expect(out.has("x-client-ip")).toBe(false);
    expect(out.has("x-forwarded-for")).toBe(false);
  });

  it("does not mutate the incoming headers", () => {
    const incoming = new Headers({ "cf-connecting-ip": "203.0.113.9" });
    edgeRequestHeaders(incoming, "s3cret");
    expect(incoming.has("x-edge-secret")).toBe(false);
  });
});
