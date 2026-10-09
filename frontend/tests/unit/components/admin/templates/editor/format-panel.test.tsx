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
