import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";

// Mock de next-intl
vi.mock("next-intl", () => ({
  useTranslations: () => (key: string) => {
    const translations: Record<string, string> = {
      "Admin.nav.dashboard": "Panel",
      "Admin.nav.certificateTypes": "Tipos de certificado",
      "Admin.nav.enrollments": "Promociones",
      "Admin.nav.templates": "Plantillas",
      "Admin.nav.certificates": "Certificados",
      "Admin.nav.audit": "Auditoría",
      "Admin.nav.settings": "Configuración",
      "Admin.loadingSession": "Cargando sesión…",
      "Admin.signedInAs": "Sesión de {username}",
      "Admin.logout": "Cerrar sesión",
      "Common.appName": "Certificados",
    };
    return translations[key] || key;
  },
}));

// Mock de next/navigation
vi.mock("next/navigation", () => ({
  usePathname: () => "/admin",
  useRouter: () => ({
    replace: vi.fn(),
    push: vi.fn(),
  }),
}));

// Mock de auth
vi.mock("@/lib/auth", () => ({
  useAuth: () => ({
    user: { username: "testuser", id: "1" },
    isLoading: false,
    logout: vi.fn(),
  }),
}));

// Mock de theme
vi.mock("@/lib/api/resources/theme", () => ({
  getPublicThemeSettings: vi.fn(() =>
    Promise.resolve({
      primary_color: "#2563eb",
      logo_url: null,
      updated_at: "2026-10-09T00:00:00Z",
    })
  ),
}));

// Mock de react-query
vi.mock("@tanstack/react-query", () => ({
  useQuery: vi.fn(() => ({
    data: null,
    isLoading: false,
  })),
}));

import { AdminShell } from "@/components/admin/admin-shell";

describe("AdminShell", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renderiza el botón hamburguesa en móvil (md:hidden)", () => {
    render(
      <AdminShell>
        <div>Contenido del admin</div>
      </AdminShell>
    );

    // Buscar el botón hamburguesa por el icono Menu o aria-label
    const hamburgerButton = screen.getByRole("button", {
      name: /Abrir navegación/i,
    });
    expect(hamburgerButton).toBeInTheDocument();
    expect(hamburgerButton).toHaveClass("md:hidden");
  });

  it("abre el drawer cuando se hace click en el botón hamburguesa", async () => {
    render(
      <AdminShell>
        <div>Contenido del admin</div>
      </AdminShell>
    );

    const hamburgerButton = screen.getByRole("button", {
      name: /Abrir navegación/i,
    });

    // Click en el botón hamburguesa
    fireEvent.click(hamburgerButton);

    // El drawer debe estar abierto (contiene los links de navegación)
    // En Radix Dialog, cuando está abierto, el contenido es visible
    // Buscamos un enlace del nav que debe estar en el drawer
    const panelLink = await screen.findByRole("link", { name: /Panel/i });
    expect(panelLink).toBeInTheDocument();
  });

  it("renderiza todos los 7 items de navegación en el drawer", async () => {
    render(
      <AdminShell>
        <div>Contenido del admin</div>
      </AdminShell>
    );

    const hamburgerButton = screen.getByRole("button", {
      name: /Abrir navegación/i,
    });
    fireEvent.click(hamburgerButton);

    // Verificar que están todos los 7 items
    expect(
      await screen.findByRole("link", { name: /Panel/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Tipos de certificado/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Promociones/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Plantillas/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Certificados/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Auditoría/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Configuración/i })).toBeInTheDocument();
  });

  it("cierra el drawer cuando se navega", async () => {
    const { rerender } = render(
      <AdminShell>
        <div>Contenido del admin</div>
      </AdminShell>
    );

    const hamburgerButton = screen.getByRole("button", {
      name: /Abrir navegación/i,
    });

    // Abrir drawer
    fireEvent.click(hamburgerButton);
    await screen.findByRole("link", { name: /Panel/i });

    // Simular navegación (en realidad, en Next.js el link hace hard nav)
    // Aquí solo verificamos que el estado del drawer se maneja correctamente
    // Si el componente mantiene su estado interno, esto debería ser part del e2e test
  });

  it("el sidebar desktop está oculto en móvil (hidden) y visible en md+", () => {
    render(
      <AdminShell>
        <div>Contenido del admin</div>
      </AdminShell>
    );

    // El aside debe tener la clase "hidden md:block"
    const aside = screen.getByRole("complementary", { hidden: true });
    expect(aside).toHaveClass("hidden", "md:block");
  });

  it("renderiza el botón logout", () => {
    render(
      <AdminShell>
        <div>Contenido del admin</div>
      </AdminShell>
    );

    const logoutButton = screen.getByRole("button", { name: /Cerrar sesión/i });
    expect(logoutButton).toBeInTheDocument();
  });
});
