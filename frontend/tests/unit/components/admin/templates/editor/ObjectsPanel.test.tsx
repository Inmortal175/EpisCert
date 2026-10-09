import { fireEvent, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { ObjectsPanel } from "@/components/admin/templates/editor/objects-panel";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

function seed() {
  useTemplateEditorStore.getState().initialize({
    templateVersionId: "v1",
    pdfSize: { width: 100, height: 200 },
    placements: [
      {
        key: "k1",
        kind: "field",
        page: 1,
        x_ratio: 0.1,
        y_ratio: 0.1,
        w_ratio: 0.2,
        h_ratio: 0.1,
        z_index: 0,
        field_definition_id: "f1",
      },
      {
        key: "k2",
        kind: "image",
        page: 1,
        x_ratio: 0.5,
        y_ratio: 0.5,
        w_ratio: 0.2,
        h_ratio: 0.1,
        z_index: 1,
        asset_id: "a1",
      },
    ],
  });
}

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("ObjectsPanel", () => {
  it("lista los objetos ordenados por z_index descendente", () => {
    seed();
    renderWithIntl(<ObjectsPanel fieldLabels={{ f1: "nombre" }} />);
    expect(screen.getByText("Objetos")).toBeInTheDocument();
    expect(screen.getByText("nombre")).toBeInTheDocument();
    expect(screen.getByText("Imagen")).toBeInTheDocument();
  });

  it("selecciona un objeto al hacer clic", () => {
    seed();
    renderWithIntl(<ObjectsPanel fieldLabels={{ f1: "nombre" }} />);
    fireEvent.click(screen.getByText("nombre"));
    expect(useTemplateEditorStore.getState().selectedKeys).toEqual(["k1"]);
  });
});
