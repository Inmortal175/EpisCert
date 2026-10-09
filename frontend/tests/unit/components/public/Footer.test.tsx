import { screen, within } from "@testing-library/react";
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

  // RN-23.7: landmark contentinfo con identidad y navegación secundaria
  it("es un landmark contentinfo con descripción del sistema", () => {
    renderWithIntl(<Footer />);

    const footer = screen.getByRole("contentinfo");
    expect(
      within(footer).getByText(
        "Verifique la autenticidad de los certificados emitidos por el sistema.",
      ),
    ).toBeInTheDocument();
  });

  it("agrupa los enlaces en una navegación etiquetada", () => {
    renderWithIntl(<Footer />);

    const nav = screen.getByRole("navigation", {
      name: "Enlaces del pie de página",
    });
    expect(
      within(nav).getByRole("link", { name: "Buscar certificados" }),
    ).toHaveAttribute("href", "/");
    expect(
      within(nav).getByRole("link", { name: "Acceso administrativo" }),
    ).toHaveAttribute("href", "/admin");
  });

  // RN-23.8: año dinámico en el aviso de derechos
  it("muestra el año actual en el aviso de derechos", () => {
    renderWithIntl(<Footer />);

    const year = String(new Date().getFullYear());
    expect(
      screen.getByText(
        `© ${year} Sistema de Generación de Certificados. Todos los derechos reservados.`,
      ),
    ).toBeInTheDocument();
  });
});
