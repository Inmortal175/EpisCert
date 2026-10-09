import { describe, it, expect, vi } from "vitest";
import { render } from "@testing-library/react";

// Mock minimal de next-intl
vi.mock("next-intl", () => ({
  useTranslations: () => () => "mocked-translation",
}));

// Mock minimal de API - no usar en tests de componentes de ren render
vi.mock("@/lib/api-client", () => ({
  ApiError: class ApiError extends Error {
    constructor(public status: number) {
      super("API Error");
    }
  },
  apiClient: {
    GET: vi.fn(),
  },
}));

import { TokenVerification } from "@/components/public/token-verification";

describe("TokenVerification", () => {
  it("renderiza sin crashing", () => {
    const { container } = render(<TokenVerification token="test-token" />);
    expect(container).toBeTruthy();
  });

  it("renderiza el componente Card", () => {
    const { container } = render(<TokenVerification token="test-token" />);
    // Verificar que hay un card (por la clase)
    const card = container.querySelector(".rounded-xl.border");
    expect(card).toBeTruthy();
  });

  it("tiene un icono ShieldCheck con clase text-success", () => {
    const { container } = render(<TokenVerification token="test-token" />);
    const icon = container.querySelector(".text-success");
    expect(icon).toBeTruthy();
  });
});
