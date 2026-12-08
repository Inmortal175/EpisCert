import type { EditorPlacement } from "@/lib/stores/template-editor-store";

export interface PlacementDiff {
  toCreate: EditorPlacement[];
  toUpdate: EditorPlacement[];
  toDelete: string[];
}

function placementEquals(a: EditorPlacement, b: EditorPlacement): boolean {
  return (
    a.page === b.page &&
    a.x_ratio === b.x_ratio &&
    a.y_ratio === b.y_ratio &&
    a.w_ratio === b.w_ratio &&
    a.h_ratio === b.h_ratio &&
    a.z_index === b.z_index &&
    (a.rotation ?? 0) === (b.rotation ?? 0) &&
    a.field_definition_id === b.field_definition_id &&
    a.asset_id === b.asset_id &&
    (a.only_if_presigned_false ?? false) ===
      (b.only_if_presigned_false ?? false) &&
    JSON.stringify(a.paragraph_format ?? null) ===
      JSON.stringify(b.paragraph_format ?? null)
  );
}

export function diffPlacements(
  original: EditorPlacement[],
  current: EditorPlacement[],
): PlacementDiff {
  const originalIds = new Set(
    original.map((placement) => placement.id).filter(Boolean) as string[],
  );
  const currentIds = new Set(
    current.map((placement) => placement.id).filter(Boolean) as string[],
  );

  const toCreate = current.filter((placement) => !placement.id);

  const toUpdate = current.filter((placement) => {
    if (!placement.id) {
      return false;
    }
    const previous = original.find((item) => item.id === placement.id);
    return previous !== undefined && !placementEquals(previous, placement);
  });

  const toDelete = [...originalIds].filter((id) => !currentIds.has(id));

  return { toCreate, toUpdate, toDelete };
}
