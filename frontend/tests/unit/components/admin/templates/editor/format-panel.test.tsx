import { fireEvent, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { FormatPanel } from "@/components/admin/templates/editor/format-panel";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { DEFAULT_PARAGRAPH_FORMAT } from "@/lib/validation";
import { renderWithIntl } from "@/tests/unit/test-utils";

function seedSelected() {
  useTemplateEditorStore.getState().initialize({
    templateVersionId: "v1",
    pdfSize: { width: 100, height: 200 },
    placements: [
      {
        key: "k1",
        id: "p1",
        kind: "field",
        page: 1,
        x_ratio: 0.1,
        y_ratio: 0.2,
        w_ratio: 0.4,
        h_ratio: 0.05,
        z_index: 0,
        field_definition_id: "f1",
        paragraph_format: { ...DEFAULT_PARAGRAPH_FORMAT },
      },
    ],
  });
  useTemplateEditorStore.getState().select("k1");
}

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("FormatPanel", () => {
  it("invita a seleccionar cuando no hay placement", () => {
    renderWithIntl(<FormatPanel />);
    expect(
      screen.getByText("Seleccione un placement para editarlo."),
    ).toBeInTheDocument();
  });

  it("renderiza los controles del formato", () => {
    seedSelected();
    renderWithIntl(<FormatPanel />);
    expect(screen.getByText("Alineación")).toBeInTheDocument();
    expect(screen.getByText("Fuente")).toBeInTheDocument();
    expect(screen.getByText("Tamaño (pt)")).toBeInTheDocument();
  });

  it("actualiza font_size_pt al cambiar el input", () => {
    seedSelected();
    renderWithIntl(<FormatPanel />);

    const size = screen.getByDisplayValue("12");
    fireEvent.change(size, { target: { value: "24" } });

    const format =
      useTemplateEditorStore.getState().placements[0].paragraph_format;
    expect(format?.font_size_pt).toBe(24);
  });

  it("ignora valores fuera de rango (zod)", () => {
    seedSelected();
    renderWithIntl(<FormatPanel />);

    const size = screen.getByDisplayValue("12");
    fireEvent.change(size, { target: { value: "999" } });

    const format =
      useTemplateEditorStore.getState().placements[0].paragraph_format;
    expect(format?.font_size_pt).toBe(12);
  });

  it("deshabilita los controles en modo lectura", () => {
    seedSelected();
    renderWithIntl(<FormatPanel readOnly />);

    expect(screen.getByDisplayValue("12")).toBeDisabled();
  });

  it("activa negrita, cursiva y subrayado", () => {
    seedSelected();
    renderWithIntl(<FormatPanel />);

    fireEvent.click(screen.getByLabelText("Negrita"));
    fireEvent.click(screen.getByLabelText("Cursiva"));
    fireEvent.click(screen.getByLabelText("Subrayado"));

    const format =
      useTemplateEditorStore.getState().placements[0].paragraph_format;
    expect(format?.bold).toBe(true);
    expect(format?.italic).toBe(true);
    expect(format?.underline).toBe(true);
  });
});

// RN-06.13 / T-243: el QR tiene su propio panel de propiedades.
describe("FormatPanel: propiedades del QR", () => {
  function seedQr(wRatio: number) {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      pdfSize: { width: 595, height: 842 },
      placements: [
        {
          key: "q",
          kind: "qr",
          page: 1,
          x_ratio: 0.7,
          y_ratio: 0.7,
          w_ratio: wRatio,
          h_ratio: (wRatio * 595) / 842,
          z_index: 0,
          asset_id: "qr1",
        },
      ],
    });
    useTemplateEditorStore.getState().select("q");
  }

  it("muestra el lado en cm y la nota de la URL de verificación", () => {
    seedQr((2.5 * 72) / 2.54 / 595);
    renderWithIntl(<FormatPanel />);
    expect(screen.getByLabelText("Lado del QR (cm)")).toHaveValue(2.5);
    expect(
      screen.getByText(/URL de verificación de cada certificado/),
    ).toBeInTheDocument();
  });

  it("cambiar el lado mantiene el QR cuadrado", () => {
    seedQr((2.5 * 72) / 2.54 / 595);
    renderWithIntl(<FormatPanel />);
    fireEvent.change(screen.getByLabelText("Lado del QR (cm)"), {
      target: { value: "4" },
    });
    const qr = useTemplateEditorStore.getState().placements[0];
    expect(qr.w_ratio * 595).toBeCloseTo((4 * 72) / 2.54, 1);
    expect(qr.h_ratio * 842).toBeCloseTo((4 * 72) / 2.54, 1);
  });

  it("avisa si el QR es menor al tamaño mínimo recomendado", () => {
    seedQr((1.5 * 72) / 2.54 / 595);
    renderWithIntl(<FormatPanel />);
    expect(screen.getByRole("status")).toHaveTextContent(/mínimo recomendado/);
  });
});
