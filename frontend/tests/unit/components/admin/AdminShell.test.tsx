import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("@/lib/auth", () => ({
  useAuth: () => ({
    user: { id: 1, username: "admin", email: "admin@example.com" },
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn(), refresh: vi.fn() }),
  usePathname: () => "/admin",
}));

import { AdminShell } from "@/components/admin/admin-shell";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("AdminShell", () => {
  it("muestra el logo de la marca en el panel admin", () => {
    renderWithIntl(
      <AdminShell>
        <p>Contenido</p>
      </AdminShell>,
    );

    expect(screen.getByTestId("brand-logo")).toBeInTheDocument();
  });

  it("muestra un icono en cada elemento de la barra de menú", () => {
    renderWithIntl(
      <AdminShell>
        <p>Contenido</p>
      </AdminShell>,
    );

    const links = within(screen.getByRole("navigation")).getAllByRole("link");

    expect(links).toHaveLength(7);
    for (const link of links) {
      expect(link.querySelector("svg")).not.toBeNull();
    }
  });
});
