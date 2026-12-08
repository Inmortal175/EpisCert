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

// RN-06.11 / T-241 y RN-06.12 / T-242.
describe("ObjectsPanel: eliminar y tooltips", () => {
  it("cada objeto tiene su botón Eliminar, sin seleccionarlo antes", () => {
    seed();
    renderWithIntl(<ObjectsPanel fieldLabels={{ f1: "Nombre" }} />);
    const deletes = screen.getAllByRole("button", { name: "Eliminar" });
    expect(deletes).toHaveLength(2);

    fireEvent.click(deletes[0]);

    const keys = useTemplateEditorStore.getState().placements.map((p) => p.key);
    expect(keys).toEqual(["k1"]);
  });

  it("el botón Eliminar se deshabilita en versiones publicadas", () => {
    seed();
    renderWithIntl(<ObjectsPanel readOnly />);
    for (const button of screen.getAllByRole("button", { name: "Eliminar" })) {
      expect(button).toBeDisabled();
    }
  });

  it("los botones de ícono muestran tooltip con su acción", () => {
    seed();
    renderWithIntl(<ObjectsPanel />);
    const tooltips = screen.getAllByRole("tooltip", { hidden: true }).map((t) => t.textContent);
    expect(tooltips).toEqual(
      expect.arrayContaining(["Eliminar", "Traer al frente", "Enviar al fondo"]),
    );
  });

  it("el QR se lista como QR, no como Imagen", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [
        {
          key: "q",
          kind: "qr",
          page: 1,
          x_ratio: 0.7,
          y_ratio: 0.7,
          w_ratio: 0.1,
          h_ratio: 0.07,
          z_index: 0,
          asset_id: "qr1",
        },
      ],
    });
    renderWithIntl(<ObjectsPanel />);
    expect(screen.getByRole("button", { name: "QR" })).toBeInTheDocument();
  });
});
