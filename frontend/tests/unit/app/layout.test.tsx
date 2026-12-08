import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("next-intl/server", () => ({
  getLocale: vi.fn(() => Promise.resolve("es-PE")),
  getMessages: vi.fn(() => Promise.resolve({})),
}));
vi.mock("next/font/google", () => ({
  Inter: () => ({ variable: "font-inter" }),
}));
vi.mock("next/headers", () => ({
  headers: vi.fn(() =>
    Promise.resolve(new Headers({ host: "certs.example.org" })),
  ),
}));
vi.mock("@/lib/public/server-api", () => ({
  fetchPublicFromServer: vi.fn(),
}));
vi.mock("@/lib/auth", () => ({ AuthProvider: () => null }));

import { generateMetadata } from "@/app/layout";
import { fetchPublicFromServer } from "@/lib/public/server-api";

describe("RootLayout generateMetadata", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // RN-25.19
  it("uses_entity_name_as_tab_title", async () => {
    vi.mocked(fetchPublicFromServer).mockResolvedValue({
      entity_name: "Colegio X",
    });

    const metadata = await generateMetadata();

    expect(metadata.title).toBe("Colegio X");
    expect(fetchPublicFromServer).toHaveBeenCalledWith(
      "/public/institution-settings",
      "certs.example.org",
    );
  });

  it("falls_back_to_default_title_when_backend_fails", async () => {
    vi.mocked(fetchPublicFromServer).mockResolvedValue(null);

    const metadata = await generateMetadata();

    expect(metadata.title).toBe("Sistema de Generación de Certificados");
  });
});
