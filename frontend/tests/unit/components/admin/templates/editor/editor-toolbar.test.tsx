import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { EditorToolbar } from "@/components/admin/templates/editor/editor-toolbar";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

const placement = (key: string, z = 0) => ({
  key,
  kind: "field" as const,
  page: 1,
  x_ratio: 0.1,
  y_ratio: 0.4,
  w_ratio: 0.3,
  h_ratio: 0.05,
  z_index: z,
  field_definition_id: "f1",
});

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("EditorToolbar", () => {
  it("muestra las herramientas de edición", () => {
    renderWithIntl(<EditorToolbar />);

    expect(screen.getByRole("button", { name: "Deshacer" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Rehacer" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Duplicar" })).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Traer al frente" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Enviar al fondo" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Alinear a la izquierda" }),
    ).toBeInTheDocument();
  });

  it("deshabilita acciones sin selección y undo/redo sin historial", () => {
    renderWithIntl(<EditorToolbar />);

    expect(screen.getByRole("button", { name: "Duplicar" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Deshacer" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Rehacer" })).toBeDisabled();
  });

  it("duplica el placement seleccionado", async () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [placement("k1")],
    });
    useTemplateEditorStore.getState().select("k1");

    renderWithIntl(<EditorToolbar />);
    await userEvent.click(screen.getByRole("button", { name: "Duplicar" }));

    expect(useTemplateEditorStore.getState().placements).toHaveLength(2);
  });

  it("deshace el último cambio", async () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [placement("k1")],
    });
    useTemplateEditorStore.getState().select("k1");

    renderWithIntl(<EditorToolbar />);
    await userEvent.click(screen.getByRole("button", { name: "Duplicar" }));
    await userEvent.click(screen.getByRole("button", { name: "Deshacer" }));

    expect(useTemplateEditorStore.getState().placements).toHaveLength(1);
  });

  it("trae al frente el placement seleccionado", async () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [placement("k1", 0), placement("k2", 5)],
    });
    useTemplateEditorStore.getState().select("k1");

    renderWithIntl(<EditorToolbar />);
    await userEvent.click(
      screen.getByRole("button", { name: "Traer al frente" }),
    );

    const updated = useTemplateEditorStore
      .getState()
      .placements.find((item) => item.key === "k1");
    expect(updated?.z_index).toBe(6);
  });
});
