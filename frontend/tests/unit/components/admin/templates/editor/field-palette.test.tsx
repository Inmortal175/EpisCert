import { act, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { FieldPalette } from "@/components/admin/templates/editor/field-palette";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

const fields = [
  {
    id: "f1",
    certificate_type_id: "c1",
    key: "nombre",
    label: "Nombre",
    source: "person" as const,
    data_type: "text" as const,
    required: true,
  },
  {
    id: "f2",
    certificate_type_id: "c1",
    key: "nota",
    label: "Nota",
    source: "enrollment" as const,
    data_type: "number" as const,
    required: false,
  },
];

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("FieldPalette", () => {
  it("lista los campos disponibles", () => {
    renderWithIntl(<FieldPalette fields={fields} />);
    expect(screen.getByText("Nombre")).toBeInTheDocument();
    expect(screen.getByText("Nota")).toBeInTheDocument();
  });

  it("agrega un placement con formato por defecto", async () => {
    renderWithIntl(<FieldPalette fields={fields} />);

    await userEvent.click(screen.getAllByRole("button", { name: /Agregar/ })[0]);

    const placements = useTemplateEditorStore.getState().placements;
    expect(placements).toHaveLength(1);
    expect(placements[0].field_definition_id).toBe("f1");
    expect(placements[0].paragraph_format?.align).toBe("center");
    expect(placements[0].paragraph_format?.valign).toBe("middle");
    expect(placements[0].x_ratio).toBe(0.1);
    expect(useTemplateEditorStore.getState().dirty).toBe(true);
  });

  it("filtra los campos ya colocados", async () => {
    renderWithIntl(<FieldPalette fields={fields} />);
    await userEvent.click(screen.getAllByRole("button", { name: /Agregar/ })[0]);

    expect(screen.queryByText("Nombre")).not.toBeInTheDocument();
    expect(screen.getByText("Nota")).toBeInTheDocument();
  });

  it("vuelve a listar un campo tras eliminarlo (re-alta)", async () => {
    renderWithIntl(<FieldPalette fields={fields} />);
    await userEvent.click(screen.getAllByRole("button", { name: /Agregar/ })[0]);
    expect(screen.queryByText("Nombre")).not.toBeInTheDocument();

    act(() => {
      useTemplateEditorStore.getState().removeSelected();
    });

    expect(screen.getByText("Nombre")).toBeInTheDocument();
    expect(useTemplateEditorStore.getState().placements).toHaveLength(0);
  });
});
