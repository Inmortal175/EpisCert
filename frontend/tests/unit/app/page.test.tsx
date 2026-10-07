import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import HomePage from "@/app/page";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("HomePage", () => {
  it("muestra el buscador por DNI", () => {
    renderWithIntl(<HomePage />);

    expect(screen.getByLabelText("DNI")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /buscar/i })).toBeInTheDocument();
  });

  it("tiene enlace de acceso administrativo a /admin en el footer", () => {
    renderWithIntl(<HomePage />);

    const adminLink = screen.getByRole("link", {
      name: "Acceso administrativo",
    });
    expect(adminLink).toHaveAttribute("href", "/admin");
  });
});
