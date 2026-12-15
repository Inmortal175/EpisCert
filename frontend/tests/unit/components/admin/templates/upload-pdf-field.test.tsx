import { fireEvent, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import {
  MAX_PDF_BYTES,
  UploadPdfField,
} from "@/components/admin/templates/upload-pdf-field";
import { renderWithIntl } from "@/tests/unit/test-utils";

function pdfFile(name = "diploma.pdf"): File {
  return new File(["%PDF-1.7 contenido"], name, {
    type: "application/pdf",
  });
}

function selectFile(file: File) {
  const input = screen.getByLabelText("Archivo PDF");
  fireEvent.change(input, { target: { files: [file] } });
}

function Harness({
  onFileChange,
}: {
  onFileChange: (file: File | null) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  return (
    <UploadPdfField
      file={file}
      onFileChange={(candidate) => {
        onFileChange(candidate);
        setFile(candidate);
      }}
    />
  );
}

describe("UploadPdfField", () => {
  it("acepta un PDF válido", async () => {
    const onFileChange = vi.fn();
    renderWithIntl(<Harness onFileChange={onFileChange} />);

    selectFile(pdfFile());

    expect(await screen.findByText(/diploma\.pdf/)).toBeInTheDocument();
    expect(onFileChange).toHaveBeenCalledWith(expect.any(File));
  });

  it("rechaza un archivo sin magic bytes PDF", async () => {
    const onFileChange = vi.fn();
    renderWithIntl(
      <UploadPdfField file={null} onFileChange={onFileChange} />,
    );

    selectFile(new File(["no soy un pdf"], "nota.txt", { type: "text/plain" }));

    expect(
      await screen.findByText("El archivo debe ser un PDF válido."),
    ).toBeInTheDocument();
    expect(onFileChange).toHaveBeenLastCalledWith(null);
  });

  it("rechaza archivos mayores a 10 MB", async () => {
    const onFileChange = vi.fn();
    renderWithIntl(
      <UploadPdfField file={null} onFileChange={onFileChange} />,
    );

    const big = pdfFile("grande.pdf");
    Object.defineProperty(big, "size", { value: MAX_PDF_BYTES + 1 });

    selectFile(big);

    expect(
      await screen.findByText("El archivo supera el máximo de 10 MB."),
    ).toBeInTheDocument();
    expect(onFileChange).toHaveBeenLastCalledWith(null);
  });
});

describe("Aviso de PDF firmado (RN-26.31)", () => {
  it("avisa que la firma de la plantilla no pasa a los certificados", () => {
    renderWithIntl(<UploadPdfField file={null} onFileChange={vi.fn()} />);

    expect(screen.getByRole("note")).toHaveTextContent(
      "no aparecerán en los certificados",
    );
  });
});
