import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { CertificateTypeForm } from "@/components/admin/certificate-types/certificate-type-form";
import { renderWithIntl } from "@/tests/unit/test-utils";

const baseProps = {
  initialValues: { code: "", name: "", description: "", active: true },
  isSubmitting: false,
  serverError: null,
  submitLabel: "Crear",
};

describe("CertificateTypeForm", () => {
  it("valida con zod antes de enviar", async () => {
    const onSubmit = vi.fn();
    renderWithIntl(<CertificateTypeForm {...baseProps} onSubmit={onSubmit} />);

    await userEvent.click(screen.getByRole("button", { name: "Crear" }));

    expect(
      (await screen.findAllByText("Este campo es obligatorio.")).length,
    ).toBeGreaterThan(0);
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("envía los valores válidos", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    renderWithIntl(<CertificateTypeForm {...baseProps} onSubmit={onSubmit} />);

    await userEvent.type(screen.getByLabelText("Código"), "PY");
    await userEvent.type(screen.getByLabelText("Nombre"), "Python");
    await userEvent.click(screen.getByRole("button", { name: "Crear" }));

    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith({
        code: "PY",
        name: "Python",
        description: undefined,
        active: true,
      }),
    );
  });

  it("muestra el error del servidor", () => {
    renderWithIntl(
      <CertificateTypeForm
        {...baseProps}
        onSubmit={vi.fn()}
        serverError="La operación entra en conflicto con el estado actual."
      />,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(
      "La operación entra en conflicto con el estado actual.",
    );
  });
});
