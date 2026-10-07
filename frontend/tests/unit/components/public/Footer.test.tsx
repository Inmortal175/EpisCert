import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Footer } from "@/components/public/footer";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("Footer", () => {
  it("tiene el enlace de acceso administrativo a /admin", () => {
    renderWithIntl(<Footer />);

    const adminLink = screen.getByRole("link", {
      name: "Acceso administrativo",
    });
    expect(adminLink).toHaveAttribute("href", "/admin");
  });
});
