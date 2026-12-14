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
  testEmailSettings,
  updateEmailSettings,
} from "@/lib/api/resources";
import { ApiError } from "@/lib/api-client";
import { renderWithIntl } from "@/tests/unit/test-utils";

const getMock = getEmailSettings as unknown as Mock;
const updateMock = updateEmailSettings as unknown as Mock;
const testMock = testEmailSettings as unknown as Mock;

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

  describe("botón Probar conexión", () => {
    const configured = {
      configured: true,
      host: "smtp.gmail.com",
      port: 587,
      username: "sender@example.com",
      from_name: "CEIS",
      from_email: "sender@example.com",
      use_tls: true,
    };

    async function loaded() {
      await waitFor(() =>
        expect(screen.getByLabelText("Correo del remitente")).toHaveValue("sender@example.com"),
      );
    }

    it("muestra el motivo cuando el servidor SMTP falla (antes no mostraba nada)", async () => {
      getMock.mockResolvedValue(configured);
      testMock.mockRejectedValue(
        new ApiError(502, {
          type: "about:blank",
          title: "Bad Gateway",
          status: 502,
          code: "email_authentication_failed",
          detail: "El servidor SMTP rechazó el usuario o la contraseña.",
        }),
      );
      renderWithIntl(<EmailSettingsForm />);
      await loaded();

      fireEvent.click(await screen.findByRole("button", { name: "Probar conexión" }));

      expect(
        await screen.findByText("El servidor SMTP rechazó el usuario o la contraseña."),
      ).toBeInTheDocument();
      expect(screen.queryByText("Correo de prueba enviado.")).not.toBeInTheDocument();
    });

    it("confirma el envío cuando la prueba funciona", async () => {
      getMock.mockResolvedValue(configured);
      testMock.mockResolvedValue({ sent: true });
      renderWithIntl(<EmailSettingsForm />);
      await loaded();

      fireEvent.click(await screen.findByRole("button", { name: "Probar conexión" }));

      expect(await screen.findByText("Correo de prueba enviado.")).toBeInTheDocument();
      expect(testMock).toHaveBeenCalledWith("sender@example.com");
    });

    it("se deshabilita mientras la prueba está en curso", async () => {
      getMock.mockResolvedValue(configured);
      let finish: (value: unknown) => void = () => {};
      testMock.mockReturnValue(new Promise((resolve) => (finish = resolve)));
      renderWithIntl(<EmailSettingsForm />);
      await loaded();

      fireEvent.click(await screen.findByRole("button", { name: "Probar conexión" }));

      const busy = await screen.findByRole("button", { name: "Probando…" });
      expect(busy).toBeDisabled();
      finish({ sent: true });
      expect(await screen.findByRole("button", { name: "Probar conexión" })).toBeEnabled();
    });

    it("borra el error anterior al reintentar", async () => {
      getMock.mockResolvedValue(configured);
      testMock
        .mockRejectedValueOnce(
          new ApiError(502, {
            type: "about:blank",
            title: "Bad Gateway",
            status: 502,
            detail: "No se pudo conectar con el servidor SMTP.",
          }),
        )
        .mockResolvedValueOnce({ sent: true });
      renderWithIntl(<EmailSettingsForm />);
      await loaded();

      const button = await screen.findByRole("button", { name: "Probar conexión" });
      fireEvent.click(button);
      expect(await screen.findByText("No se pudo conectar con el servidor SMTP.")).toBeInTheDocument();
      fireEvent.click(await screen.findByRole("button", { name: "Probar conexión" }));

      await waitFor(() =>
        expect(screen.queryByText("No se pudo conectar con el servidor SMTP.")).not.toBeInTheDocument(),
      );
      expect(await screen.findByText("Correo de prueba enviado.")).toBeInTheDocument();
    });
  });
});
