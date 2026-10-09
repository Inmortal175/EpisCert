import { describe, expect, it } from "vitest";

import VerifyTokenPage from "@/app/verify/[token]/page";

describe("VerifyTokenPage", () => {
  it("construye la página de verificación con el token", async () => {
    const element = await VerifyTokenPage({
      params: Promise.resolve({ token: "tok-1" }),
    });
    expect(element).toBeTruthy();
  });
});
