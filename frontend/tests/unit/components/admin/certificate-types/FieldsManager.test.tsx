import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listFieldDefinitions: vi.fn(),
  createFieldDefinition: vi.fn(),
  updateFieldDefinition: vi.fn(),
  deleteFieldDefinition: vi.fn(),
}));

import { FieldsManager } from "@/components/admin/certificate-types/fields-manager";
import {
  createFieldDefinition,
  listFieldDefinitions,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listFieldDefinitions as unknown as Mock;
const createMock = createFieldDefinition as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  listMock.mockResolvedValue([]);
  createMock.mockResolvedValue({ id: "f1" });
});

describe("FieldsManager", () => {
  it("muestra el estado vacío sin campos", async () => {
    renderWithIntl(<FieldsManager certificateTypeId="ct1" />);
    expect(
      await screen.findByText("Aún no hay campos definidos."),
    ).toBeInTheDocument();
  });

  it("agrega los campos base (DNI, Nombre, Email)", async () => {
    renderWithIntl(<FieldsManager certificateTypeId="ct1" />);
    fireEvent.click(
      await screen.findByRole("button", { name: /Agregar campos base/ }),
    );

    await waitFor(() => expect(createMock).toHaveBeenCalledTimes(3));
    expect(createMock).toHaveBeenCalledWith(
      "ct1",
      expect.objectContaining({ key: "dni", source_path: "dni" }),
    );
  });

  it("agrega un campo manual", async () => {
    renderWithIntl(<FieldsManager certificateTypeId="ct1" />);

    fireEvent.change(await screen.findByLabelText("Clave"), {
      target: { value: "nota" },
    });
    fireEvent.change(screen.getByLabelText("Etiqueta"), {
      target: { value: "Nota" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Agregar campo" }));

    await waitFor(() =>
      expect(createMock).toHaveBeenCalledWith(
        "ct1",
        expect.objectContaining({ key: "nota", label: "Nota" }),
      ),
    );
  });
});
