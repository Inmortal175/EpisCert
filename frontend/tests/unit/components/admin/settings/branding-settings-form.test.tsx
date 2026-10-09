import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";

// Mock de react-intl
vi.mock("next-intl", () => ({
  useTranslations: () => (key: string) => {
    const translations: Record<string, string> = {
      "admin.settings.branding.page_title": "Identidad Visual",
      "admin.settings.branding.primary_color_label": "Color primario",
      "admin.settings.branding.color_description": "Código hex",
      "admin.settings.branding.color_preview": "Vista previa",
      "admin.settings.branding.preview_text": "Este es el color primario",
      "admin.settings.branding.logo_coming_soon": "El logo estará pronto",
      "admin.settings.branding.save_button": "Guardar",
      "admin.settings.branding.saving": "Guardando…",
      "admin.settings.branding.saved_successfully": "Guardado",
      "admin.settings.branding.save_error": "Error",
    };
    return translations[key] || key;
  },
}));

// Mock de react-hook-form y zod
vi.mock("react-hook-form", () => ({
  useForm: vi.fn(() => ({
    control: {},
    handleSubmit: (onSubmit: Function) => async (e: Event) => {
      e.preventDefault();
      await onSubmit({ primary_color: "#2563eb" });
    },
    watch: vi.fn(() => "#2563eb"),
    formState: { errors: {} },
  })),
}));

vi.mock("@hookform/resolvers/zod");

// Mock de API
vi.mock("@/lib/api/resources/theme", () => ({
  getThemeSettings: vi.fn(() =>
    Promise.resolve({
      primary_color: "#2563eb",
      logo_url: null,
      updated_at: "2026-10-09T00:00:00Z",
    })
  ),
  updateThemeSettings: vi.fn((data) =>
    Promise.resolve({
      primary_color: data.primary_color,
      logo_url: null,
      updated_at: "2026-10-09T00:00:00Z",
    })
  ),
}));

// Mock de react-query
vi.mock("@tanstack/react-query", () => ({
  useQuery: vi.fn(() => ({
    data: {
      primary_color: "#2563eb",
      logo_url: null,
      updated_at: "2026-10-09T00:00:00Z",
    },
    isLoading: false,
  })),
  useMutation: vi.fn(() => ({
    mutateAsync: vi.fn(),
    isPending: false,
    isSuccess: false,
    isError: false,
  })),
}));

// Mock de contrast
vi.mock("@/lib/theme/contrast", () => ({
  getForegroundColor: vi.fn(() => "#ffffff"),
}));

import { BrandingSettingsForm } from "@/components/admin/settings/branding-settings-form";

describe("BrandingSettingsForm", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renderiza el formulario con el label del color primario", () => {
    render(<BrandingSettingsForm />);

    // Verificar que el label está presente
    expect(screen.getByText("Color primario")).toBeInTheDocument();
  });

  it("muestra el botón de guardar", () => {
    render(<BrandingSettingsForm />);

    // Verificar que el botón está presente
    expect(screen.getByText("Guardar")).toBeInTheDocument();
  });

  it("muestra el aviso de logo próximamente", () => {
    render(<BrandingSettingsForm />);

    // Verificar que el aviso está presente
    expect(
      screen.getByText(/El logo estará pronto/)
    ).toBeInTheDocument();
  });

  it("renderiza el input color picker nativo", () => {
    render(<BrandingSettingsForm />);

    // Verificar que hay un input de color
    const colorInputs = screen.getAllByDisplayValue("#2563eb");
    expect(colorInputs.length).toBeGreaterThan(0);
  });
});
