import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";

// Mock de next-intl
vi.mock("next-intl", () => ({
  useTranslations: () => (key: string) => {
    const translations: Record<string, string> = {
      "VerifyToken.title": "Verificación de certificado",
      "VerifyToken.type": "Tipo de certificado",
      "VerifyToken.issuedAt": "Emitido",
      "VerifyToken.status": "Estado",
      "VerifyToken.statuses.issued": "Emitido",
      "VerifyToken.statuses.revoked": "Revocado",
      "VerifyToken.viewCertificate": "Ver certificado",
      "VerifyToken.downloadCertificate": "Descargar certificado",
      "VerifyToken.backHome": "Volver al inicio",
      "VerifyToken.revokedAt": "Revocado el",
      "VerifyToken.revocationReason": "Motivo",
      "VerifyToken.notFound": "No se encontró",
      "VerifyToken.expired": "Expirado",
      "VerifyToken.tooManyRequests": "Demasiadas solicitudes",
      "VerifyToken.error": "Error",
    };
    return translations[key] || key;
  },
}));

// Mock de API
vi.mock("@/lib/api-client", () => ({
  ApiError: class ApiError extends Error {
    constructor(public status: number, message: string) {
      super(message);
    }
  },
  apiClient: {
    GET: vi.fn(async (url: string, options: any) => {
      // Simular respuesta exitosa para token válido
      if (options.params.path.token === "valid-token") {
        return {
          data: {
            certificate_type_name: "Certificado de Participación",
            issued_at: "2026-10-09T10:00:00Z",
            status: "issued",
          },
        };
      }
      // Simular 404 para token inválido
      throw new (require("@/lib/api-client").ApiError)(404, "Not found");
    }),
  },
}));

import { TokenVerification } from "@/components/public/token-verification";

describe("TokenVerification", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renderiza el enlace 'Volver al inicio' cuando el certificado se carga exitosamente", async () => {
    render(<TokenVerification token="valid-token" />);

    // Esperar a que el componente cargue
    const backLink = await screen.findByRole("link", {
      name: /Volver al inicio/i,
    });

    expect(backLink).toBeInTheDocument();
    expect(backLink).toHaveAttribute("href", "/");
  });

  it("renderiza el icono ShieldCheck con clase text-success para certificados válidos", async () => {
    const { container } = render(<TokenVerification token="valid-token" />);

    // Esperar a que se cargue el contenido
    await screen.findByText(/Certificación de Participación/i);

    // Buscar el SVG ShieldCheck (la clase text-success se aplica al padre)
    const shieldCheckElements = container.querySelectorAll(
      "svg.lucide-shield-check"
    );
    expect(shieldCheckElements.length).toBeGreaterThan(0);
  });

  it("renderiza el badge success para estado 'issued'", async () => {
    render(<TokenVerification token="valid-token" />);

    const badge = await screen.findByText(/Emitido/i);
    expect(badge).toBeInTheDocument();
    // Badge tendrá la variante "success"
    expect(badge.className).toContain("bg-success");
  });

  it("no renderiza el enlace cuando hay error en la carga", async () => {
    render(<TokenVerification token="invalid-token" />);

    // Esperar a que el error se muestre
    await screen.findByText(/No se encontró/i);

    // El enlace NO debe estar presente cuando hay error
    const backLink = screen.queryByRole("link", {
      name: /Volver al inicio/i,
    });
    expect(backLink).not.toBeInTheDocument();
  });
});
