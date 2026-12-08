import { describe, expect, it } from "vitest";

import { diffPlacements } from "@/lib/editor/diff";
import type { EditorPlacement } from "@/lib/stores/template-editor-store";

function placement(overrides: Partial<EditorPlacement> = {}): EditorPlacement {
  return {
    key: overrides.key ?? "k1",
    kind: "field",
    page: 1,
    x_ratio: 0.1,
    y_ratio: 0.2,
    w_ratio: 0.4,
    h_ratio: 0.05,
    z_index: 0,
    field_definition_id: "f1",
    ...overrides,
  };
}

describe("diffPlacements", () => {
  it("detecta placements nuevos (sin id)", () => {
    const result = diffPlacements([], [placement()]);
    expect(result.toCreate).toHaveLength(1);
    expect(result.toUpdate).toHaveLength(0);
    expect(result.toDelete).toHaveLength(0);
  });

  it("detecta placements modificados", () => {
    const original = [placement({ id: "p1", x_ratio: 0.1 })];
    const current = [placement({ id: "p1", x_ratio: 0.5 })];
    const result = diffPlacements(original, current);
    expect(result.toUpdate).toHaveLength(1);
    expect(result.toCreate).toHaveLength(0);
  });

  it("detecta placements eliminados por id", () => {
    const original = [placement({ id: "p1" })];
    const result = diffPlacements(original, []);
    expect(result.toDelete).toEqual(["p1"]);
  });

  it("no reporta cambios si todo es igual", () => {
    const original = [placement({ id: "p1" })];
    const result = diffPlacements(original, [placement({ id: "p1" })]);
    expect(result.toCreate).toHaveLength(0);
    expect(result.toUpdate).toHaveLength(0);
    expect(result.toDelete).toHaveLength(0);
  });

  it("nunca trata un placement nuevo como update/delete", () => {
    const result = diffPlacements([], [placement()]);
    expect(result.toUpdate).toHaveLength(0);
    expect(result.toDelete).toHaveLength(0);
  });

  // RN-06.14
  it.each<[string, Partial<EditorPlacement>]>([
    ["rotation", { rotation: 90 }],
    ["only_if_presigned_false", { only_if_presigned_false: true }],
    ["asset_id", { asset_id: "a2" }],
    ["field_definition_id", { field_definition_id: "f2" }],
  ])("detecta un cambio solo de %s", (_name, change) => {
    const result = diffPlacements(
      [placement({ id: "p1" })],
      [placement({ id: "p1", ...change })],
    );
    expect(result.toUpdate).toHaveLength(1);
  });

  it("trata la ausencia de giro igual que 0", () => {
    const result = diffPlacements(
      [placement({ id: "p1" })],
      [placement({ id: "p1", rotation: 0, only_if_presigned_false: false })],
    );
    expect(result.toUpdate).toHaveLength(0);
  });
});
