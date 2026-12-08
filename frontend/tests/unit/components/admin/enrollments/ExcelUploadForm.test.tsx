import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listFieldDefinitions: vi.fn(),
  uploadEnrollmentExcel: vi.fn(),
  enrollmentErrorsCsvUrl: (id: string, batchId: string) =>
    `/api/v1/enrollments/${id}/batches/${batchId}/errors.csv`,
  enrollmentTemplateUrl: (id: string) =>
    `/api/v1/enrollments/${id}/template.xlsx`,
}));

import { ExcelUploadForm } from "@/components/admin/enrollments/excel-upload-form";
import {
  listFieldDefinitions,
  uploadEnrollmentExcel,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const fieldsMock = listFieldDefinitions as unknown as Mock;
const uploadMock = uploadEnrollmentExcel as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  fieldsMock.mockResolvedValue([
    { id: "f1", key: "dni", label: "DNI" },
    { id: "f2", key: "nota", label: "Nota" },
  ]);
});

function render() {
  return renderWithIntl(
    <ExcelUploadForm enrollmentId="e1" certificateTypeId="ct1" />,
  );
}

describe("ExcelUploadForm", () => {
  it("precarga un mapeo a partir de los campos", async () => {
    render();
    await waitFor(() =>
      expect(screen.getByDisplayValue("DNI")).toBeInTheDocument(),
    );
    expect(screen.getByDisplayValue("Nota")).toBeInTheDocument();
  });

  it("exige un archivo antes de procesar", async () => {
    render();
    const button = await screen.findByRole("button", {
      name: "Procesar archivo",
    });
    fireEvent.click(button);
    await screen.findByText("Selecciona un archivo .xlsx.");
    expect(uploadMock).not.toHaveBeenCalled();
  });

  it("sube el archivo y muestra el reporte con enlace de errores", async () => {
    uploadMock.mockResolvedValue({
      batch_id: "b1",
      total_rows: 2,
      ok_rows: 1,
      error_rows: 1,
      skipped_rows: 0,
      errors_csv_url: "/x/errors.csv",
    });
    render();

    const input = await screen.findByLabelText("Archivo Excel (.xlsx)");
    fireEvent.change(input, {
      target: { files: [new File(["x"], "data.xlsx")] },
    });
    fireEvent.click(screen.getByRole("button", { name: "Procesar archivo" }));

    await waitFor(() => expect(uploadMock).toHaveBeenCalled());
    await screen.findByText("Resultado de la carga");
    expect(
      screen.getByRole("link", { name: /Descargar errores/ }),
    ).toHaveAttribute(
      "href",
      "/api/v1/enrollments/e1/batches/b1/errors.csv",
    );
  });

  it("guía a definir campos cuando el tipo no tiene", async () => {
    fieldsMock.mockResolvedValue([]);
    render();

    expect(
      await screen.findByText(/no tiene campos definidos/),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: /Descargar plantilla/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Procesar archivo" }),
    ).not.toBeInTheDocument();
  });

  // RN-04.12
  it("avisa los cambios de correo que hizo la carga", async () => {
    uploadMock.mockResolvedValue({
      batch_id: "b1",
      total_rows: 1,
      ok_rows: 1,
      error_rows: 0,
      skipped_rows: 0,
      errors_csv_url: null,
      email_changes: [
        {
          source_row: 1,
          dni: "12345678",
          full_name: "Ana",
          previous: "old@example.com",
          new: "new@example.com",
        },
      ],
    });
    render();

    const input = await screen.findByLabelText("Archivo Excel (.xlsx)");
    fireEvent.change(input, {
      target: { files: [new File(["x"], "data.xlsx")] },
    });
    fireEvent.click(screen.getByRole("button", { name: "Procesar archivo" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Se actualizaron correos (1)");
    expect(alert).toHaveTextContent(
      "Ana (DNI 12345678): old@example.com → new@example.com",
    );
  });
});
