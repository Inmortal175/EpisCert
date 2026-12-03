import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

const previewInstitutionEmail = vi.fn();

vi.mock("@/lib/api/resources/institution", () => ({
  previewInstitutionEmail: (...args: unknown[]) => previewInstitutionEmail(...args),
}));

import { CertificateEmailPreview } from "@/components/admin/settings/certificate-email-preview";

const draft = {
  entity_name: "Instituto Demo",
  pdf_author: "",
  contact_email: "informes@demo.edu.pe",
  contact_phone: "",
  website: "",
  address: "",
  certificate_email_subject: "Su certificado",
  certificate_email_body: "Revise {verification_url}",
};

describe("CertificateEmailPreview (RN-25.15)", () => {
  beforeEach(() => {
    previewInstitutionEmail.mockReset();
  });

  it("renders the server HTML inside an isolated frame without scripts", async () => {
    previewInstitutionEmail.mockResolvedValue("<p>Hola Persona de ejemplo</p>");

    render(<CertificateEmailPreview values={draft} />);

    const frame = await screen.findByTitle("Vista previa del correo");
    expect(frame.tagName).toBe("IFRAME");
    expect(frame.getAttribute("srcdoc")).toContain("Hola Persona de ejemplo");
    expect(frame.getAttribute("sandbox")).toBe("");
  });

  it("sends the current draft to the preview endpoint without saving it", async () => {
    previewInstitutionEmail.mockResolvedValue("<p>x</p>");

    render(<CertificateEmailPreview values={draft} />);

    await waitFor(() => expect(previewInstitutionEmail).toHaveBeenCalledWith(draft));
  });

  it("shows the API message when the draft is invalid", async () => {
    previewInstitutionEmail.mockRejectedValue(new Error("El correo de contacto no es válido."));

    render(<CertificateEmailPreview values={draft} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("El correo de contacto no es válido.");
  });
});

describe("CertificateEmailPreview device view (RN-25.18)", () => {
  beforeEach(() => {
    previewInstitutionEmail.mockReset();
    previewInstitutionEmail.mockResolvedValue("<p>x</p>");
  });

  it("shows the desktop width by default and switches to mobile width", async () => {
    const user = userEvent.setup();
    render(<CertificateEmailPreview values={draft} />);

    const frame = await screen.findByTitle("Vista previa del correo");
    expect(frame.style.width).toBe("560px");
    expect(screen.getByRole("button", { name: "Escritorio" })).toHaveAttribute("aria-pressed", "true");

    await user.click(screen.getByRole("button", { name: "Móvil" }));

    expect(frame.style.width).toBe("390px");
    expect(screen.getByRole("button", { name: "Móvil" })).toHaveAttribute("aria-pressed", "true");
  });
});
