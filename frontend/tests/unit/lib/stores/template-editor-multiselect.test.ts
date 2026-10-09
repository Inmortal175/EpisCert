import { beforeEach, describe, expect, it } from "vitest";

import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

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
        kind: "field",
        page: 1,
        x_ratio: 0.5,
        y_ratio: 0.5,
        w_ratio: 0.2,
        h_ratio: 0.1,
        z_index: 1,
        field_definition_id: "f2",
      },
    ],
  });
}

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("template editor store — multi-selección", () => {
  it("toggleSelect agrega y quita la selección", () => {
    seed();
    const store = useTemplateEditorStore.getState();
    store.toggleSelect("k1");
    store.toggleSelect("k2");
    expect(useTemplateEditorStore.getState().selectedKeys).toEqual(["k1", "k2"]);

    useTemplateEditorStore.getState().toggleSelect("k1");
    expect(useTemplateEditorStore.getState().selectedKeys).toEqual(["k2"]);
  });

  it("nudgeSelected mueve y limita dentro de la página", () => {
    seed();
    useTemplateEditorStore.getState().select("k1");
    useTemplateEditorStore.getState().nudgeSelected(0.05, -0.5);
    const placement = useTemplateEditorStore.getState().placements[0];
    expect(placement.x_ratio).toBeCloseTo(0.15);
    expect(placement.y_ratio).toBe(0);
  });

  it("bringSelectedToFront sube el z_index por encima del resto", () => {
    seed();
    useTemplateEditorStore.getState().select("k1");
    useTemplateEditorStore.getState().bringSelectedToFront();
    const [first, second] = useTemplateEditorStore.getState().placements;
    expect(first.z_index).toBeGreaterThan(second.z_index);
  });

  it("removeSelected elimina todos los seleccionados", () => {
    seed();
    useTemplateEditorStore.getState().select("k1");
    useTemplateEditorStore.getState().toggleSelect("k2");
    useTemplateEditorStore.getState().removeSelected();
    expect(useTemplateEditorStore.getState().placements).toHaveLength(0);
    expect(useTemplateEditorStore.getState().selectedKeys).toEqual([]);
  });

  it("duplicatePlacement selecciona la copia", () => {
    seed();
    useTemplateEditorStore.getState().addPlacement({
      kind: "image",
      page: 1,
      x_ratio: 0.3,
      y_ratio: 0.3,
      w_ratio: 0.1,
      h_ratio: 0.1,
      z_index: 2,
      asset_id: "a1",
    });
    const key = useTemplateEditorStore.getState().selectedId as string;
    useTemplateEditorStore.getState().duplicatePlacement(key);
    const copy = useTemplateEditorStore.getState().placements.at(-1);
    expect(copy?.key).toBe(useTemplateEditorStore.getState().selectedId);
    expect(copy?.id).toBeUndefined();
  });
});
