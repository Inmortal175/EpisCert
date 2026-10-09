import { describe, expect, it } from "vitest";

import { GET } from "@/app/verify/route";

describe("GET /verify", () => {
  it("redirige permanentemente (301) a la home", () => {
    const response = GET(new Request("http://localhost/verify"));
    expect(response.status).toBe(301);
    expect(response.headers.get("location")).toBe("http://localhost/");
  });
});
