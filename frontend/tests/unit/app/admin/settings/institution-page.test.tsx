import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api/resources/institution", () => ({
  retrieveInstitutionSettings: vi.fn().mockResolvedValue({
    entity_name: "",
    pdf_author: "",
    contact_email: "",
    contact_phone: "",
    website: "",
    address: "",
    certificate_email_subject: "Tu certificado está disponible",
    certificate_email_body: "Revise {verification_url}",
  }),
  updateInstitutionSettings: vi.fn(),
  previewInstitutionEmail: vi.fn().mockResolvedValue("<p>Vista previa de prueba</p>"),
}));

vi.mock("@/components/admin/settings/branding-settings-form", () => ({
  BrandingSettingsForm: () => <p>Editor de color y logo</p>,
}));

import InstitutionSettingsPage from "@/app/admin/settings/institution/page";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("InstitutionSettingsPage (RF-25)", () => {
  it("shows text settings and visual identity on one page (una sola pantalla)", async () => {
    renderWithIntl(<InstitutionSettingsPage />);

    expect(await screen.findByRole("heading", { name: "Identidad" })).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre de la entidad")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Identidad visual" })).toBeInTheDocument();
    expect(screen.getByText("Editor de color y logo")).toBeInTheDocument();
  });

  it("asks for contact data (correo, teléfono, web y dirección) in the text settings", async () => {
    renderWithIntl(<InstitutionSettingsPage />);

    expect(await screen.findByLabelText("Correo de contacto")).toBeInTheDocument();
    expect(screen.getByLabelText("Teléfono")).toBeInTheDocument();
    expect(screen.getByLabelText("Sitio web")).toBeInTheDocument();
    expect(screen.getByLabelText("Dirección")).toBeInTheDocument();
  });

  it("shows the email preview card inside the Identidad page (RN-25.15)", async () => {
    renderWithIntl(<InstitutionSettingsPage />);

    expect(await screen.findByRole("region", { name: "Vista previa del correo" })).toBeInTheDocument();
  });
});
