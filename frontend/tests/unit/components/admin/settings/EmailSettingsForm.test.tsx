import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  getEmailSettings: vi.fn(),
  updateEmailSettings: vi.fn(),
  testEmailSettings: vi.fn(),
}));

import { EmailSettingsForm } from "@/components/admin/settings/email-settings-form";
import {
  getEmailSettings,
  updateEmailSettings,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const getMock = getEmailSettings as unknown as Mock;
const updateMock = updateEmailSettings as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  getMock.mockResolvedValue({
    configured: false,
    host: null,
    port: null,
    username: null,
    from_name: null,
    from_email: null,
    use_tls: true,
  });
});

describe("EmailSettingsForm", () => {
  it("renderiza los campos de configuración SMTP", async () => {
    renderWithIntl(<EmailSettingsForm />);

    expect(await screen.findByLabelText("Host")).toBeInTheDocument();
    expect(screen.getByLabelText("Contraseña")).toBeInTheDocument();
  });

  it("envía la configuración al guardar", async () => {
    updateMock.mockResolvedValue({ configured: true });
    renderWithIntl(<EmailSettingsForm />);

    const host = await screen.findByLabelText("Host");
    fireEvent.change(host, { target: { value: "smtp.gmail.com" } });
    fireEvent.submit(host.closest("form") as HTMLFormElement);

    await waitFor(() => expect(updateMock).toHaveBeenCalled());
  });
});
