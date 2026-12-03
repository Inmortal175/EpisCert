import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { renderWithIntl } from "@/tests/unit/test-utils";

const getThemeMock = vi.fn();
const updateThemeMock = vi.fn();
const uploadAssetMock = vi.fn();

vi.mock("@/lib/api/resources/theme", () => ({
  getThemeSettings: (...args: unknown[]) => getThemeMock(...args),
  updateThemeSettings: (...args: unknown[]) => updateThemeMock(...args),
}));

vi.mock("@/lib/api/resources/assets", () => ({
  uploadAsset: (...args: unknown[]) => uploadAssetMock(...args),
}));

import { BrandingSettingsForm } from "@/components/admin/settings/branding-settings-form";

describe("BrandingSettingsForm: logo (RF-24)", () => {
  beforeEach(() => {
    getThemeMock.mockReset();
    updateThemeMock.mockReset();
    uploadAssetMock.mockReset();
  });

  it("shows the default logo badge and disables reset when no logo was uploaded", async () => {
    getThemeMock.mockResolvedValue({
      primary_color: "#2563eb",
      logo_url: "/api/v1/public/theme-settings/logo",
      logo_is_default: true,
      updated_at: "2026-10-09T18:00:00-05:00",
    });
    renderWithIntl(<BrandingSettingsForm />);

    expect(await screen.findByTestId("logo-badge")).toHaveTextContent(/por defecto/i);
    expect(screen.getByRole("button", { name: /restaurar logo por defecto/i })).toBeDisabled();
  });

  it("uploads a logo and links it to the theme", async () => {
    getThemeMock.mockResolvedValue({
      primary_color: "#2563eb",
      logo_url: "/api/v1/public/theme-settings/logo",
      logo_is_default: true,
      updated_at: "2026-10-09T18:00:00-05:00",
    });
    uploadAssetMock.mockResolvedValue({ id: "3f2c1a00-0000-4000-8000-000000000001", kind: "logo" });
    updateThemeMock.mockResolvedValue({
      primary_color: "#2563eb",
      logo_url: "/api/v1/public/theme-settings/logo",
      logo_is_default: false,
      updated_at: "2026-10-09T18:05:00-05:00",
    });
    renderWithIntl(<BrandingSettingsForm />);
    await screen.findByTestId("logo-badge");

    const file = new File(["png"], "logo.png", { type: "image/png" });
    await userEvent.upload(screen.getByLabelText(/logo/i, { selector: "input[type=file]" }), file);
    await userEvent.click(screen.getByRole("button", { name: /subir logo/i }));

    await waitFor(() => expect(updateThemeMock).toHaveBeenCalledWith({
      logo_asset_id: "3f2c1a00-0000-4000-8000-000000000001",
    }));
    expect(uploadAssetMock).toHaveBeenCalledWith("logo", file);
    expect(await screen.findByTestId("logo-badge")).toHaveTextContent(/personalizado/i);
  });

  it("restores the default logo by clearing the linked asset", async () => {
    getThemeMock.mockResolvedValue({
      primary_color: "#2563eb",
      logo_url: "/api/v1/public/theme-settings/logo",
      logo_is_default: false,
      updated_at: "2026-10-09T18:05:00-05:00",
    });
    updateThemeMock.mockResolvedValue({
      primary_color: "#2563eb",
      logo_url: "/api/v1/public/theme-settings/logo",
      logo_is_default: true,
      updated_at: "2026-10-09T18:06:00-05:00",
    });
    renderWithIntl(<BrandingSettingsForm />);

    await userEvent.click(await screen.findByRole("button", { name: /restaurar logo por defecto/i }));

    await waitFor(() => expect(updateThemeMock).toHaveBeenCalledWith({ logo_asset_id: null }));
    expect(await screen.findByTestId("logo-badge")).toHaveTextContent(/por defecto/i);
  });
});
