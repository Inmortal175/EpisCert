import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: pushMock }),
}));

vi.mock("@/lib/api/resources", () => ({
  createTemplateVersion: vi.fn(),
}));

import { NewVersionDialog } from "@/components/admin/templates/new-version-dialog";
import { createTemplateVersion } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const createMock = createTemplateVersion as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("NewVersionDialog", () => {
  it("exige un archivo antes de crear", async () => {
    renderWithIntl(<NewVersionDialog templateId="t1" />);

    await userEvent.click(screen.getByRole("button", { name: "Nueva versión" }));
    await userEvent.click(screen.getByRole("button", { name: "Crear versión" }));

    expect(
      await screen.findByText("Seleccione un archivo PDF."),
    ).toBeInTheDocument();
    expect(createMock).not.toHaveBeenCalled();
  });

  it("crea la versión y navega al editor", async () => {
    createMock.mockResolvedValue({ id: "v1" });
    renderWithIntl(<NewVersionDialog templateId="t1" />);

    await userEvent.click(screen.getByRole("button", { name: "Nueva versión" }));
    const input = screen.getByLabelText("Archivo PDF");
    fireEvent.change(input, {
      target: { files: [new File(["%PDF-1.7"], "d.pdf")] },
    });
    await screen.findByText(/d\.pdf/);
    await userEvent.click(screen.getByRole("button", { name: "Crear versión" }));

    await waitFor(() =>
      expect(createMock).toHaveBeenCalledWith(
        "t1",
        expect.any(File),
        false,
      ),
    );
    await waitFor(() =>
      expect(pushMock).toHaveBeenCalledWith("/admin/templates/t1/versions/v1"),
    );
  });

  it("envía pdf_presigned cuando se activa el toggle", async () => {
    createMock.mockResolvedValue({ id: "v1" });
    renderWithIntl(<NewVersionDialog templateId="t1" />);

    await userEvent.click(screen.getByRole("button", { name: "Nueva versión" }));
    fireEvent.change(screen.getByLabelText("Archivo PDF"), {
      target: { files: [new File(["%PDF-1.7"], "d.pdf")] },
    });
    await screen.findByText(/d\.pdf/);
    await userEvent.click(screen.getByLabelText("PDF pre-firmado"));
    await userEvent.click(screen.getByRole("button", { name: "Crear versión" }));

    await waitFor(() =>
      expect(createMock).toHaveBeenCalledWith("t1", expect.any(File), true),
    );
  });
});
