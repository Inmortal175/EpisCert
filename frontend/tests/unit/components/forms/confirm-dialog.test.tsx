import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Button } from "@/components/ui/button";
import { renderWithIntl } from "@/tests/unit/test-utils";

function setup(onConfirm: () => void) {
  renderWithIntl(
    <ConfirmDialog
      trigger={<Button>Desactivar</Button>}
      title="Desactivar tipo"
      description="Esta acción desactiva el tipo de certificado."
      confirmLabel="Desactivar"
      onConfirm={onConfirm}
    />,
  );
}

describe("ConfirmDialog", () => {
  it("llama a onConfirm al confirmar", async () => {
    const onConfirm = vi.fn();
    setup(onConfirm);

    await userEvent.click(screen.getByRole("button", { name: "Desactivar" }));
    const dialog = screen.getByRole("alertdialog");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Desactivar" }),
    );

    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("no llama a onConfirm al cancelar", async () => {
    const onConfirm = vi.fn();
    setup(onConfirm);

    await userEvent.click(screen.getByRole("button", { name: "Desactivar" }));
    await userEvent.click(screen.getByRole("button", { name: "Cancelar" }));

    expect(onConfirm).not.toHaveBeenCalled();
  });
});
