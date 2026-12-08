import type {
  FieldPlacementRead,
  FieldPlacementWrite,
  ImagePlacementRead,
  ImagePlacementWrite,
  ParagraphFormat,
  PlacementWrite,
} from "@/lib/api/resources";
import {
  DEFAULT_PARAGRAPH_FORMAT,
  paragraphFormatSchema,
  type ParagraphFormatValues,
} from "@/lib/validation";
import { behaviorOf } from "@/lib/editor/placement-kinds";
import type { EditorPlacement } from "@/lib/stores/template-editor-store";

function normalizeParagraphFormat(
  format: ParagraphFormat | undefined,
): ParagraphFormatValues | undefined {
  if (!format) {
    return undefined;
  }
  const candidate = {
    ...format,
    font_size_pt: Number(format.font_size_pt),
    line_height: Number(format.line_height),
  };
  const parsed = paragraphFormatSchema.safeParse(candidate);
  return parsed.success ? parsed.data : { ...DEFAULT_PARAGRAPH_FORMAT };
}

export function fromFieldPlacementRead(
  placement: FieldPlacementRead,
): EditorPlacement {
  return {
    key: placement.id ?? crypto.randomUUID(),
    id: placement.id,
    kind: "field",
    page: placement.page,
    x_ratio: Number(placement.x_ratio),
    y_ratio: Number(placement.y_ratio),
    w_ratio: Number(placement.w_ratio),
    h_ratio: Number(placement.h_ratio),
    z_index: placement.z_index,
    rotation: Number(placement.rotation ?? 0),
    field_definition_id: placement.field_definition_id,
    paragraph_format: normalizeParagraphFormat(placement.paragraph_format),
  };
}

export function fromImagePlacementRead(
  placement: ImagePlacementRead,
): EditorPlacement {
  return {
    key: placement.id ?? crypto.randomUUID(),
    id: placement.id,
    // RN-06.13: el QR es un tipo propio del editor aunque se guarde como imagen.
    kind: placement.asset_kind === "qr" ? "qr" : "image",
    page: placement.page,
    x_ratio: Number(placement.x_ratio),
    y_ratio: Number(placement.y_ratio),
    w_ratio: Number(placement.w_ratio),
    h_ratio: Number(placement.h_ratio),
    z_index: placement.z_index,
    rotation: Number(placement.rotation ?? 0),
    asset_id: placement.asset_id,
    only_if_presigned_false: placement.only_if_presigned_false,
  };
}

export function toFieldPlacementWrite(
  placement: EditorPlacement,
): FieldPlacementWrite {
  return {
    kind: "field",
    field_definition_id: placement.field_definition_id ?? "",
    page: placement.page,
    x_ratio: placement.x_ratio,
    y_ratio: placement.y_ratio,
    w_ratio: placement.w_ratio,
    h_ratio: placement.h_ratio,
    z_index: placement.z_index,
    rotation: Number(placement.rotation ?? 0),
    paragraph_format: placement.paragraph_format as ParagraphFormat,
  };
}

export function toImagePlacementWrite(
  placement: EditorPlacement,
): ImagePlacementWrite {
  return {
    kind: "image",
    asset_id: placement.asset_id ?? "",
    page: placement.page,
    x_ratio: placement.x_ratio,
    y_ratio: placement.y_ratio,
    w_ratio: placement.w_ratio,
    h_ratio: placement.h_ratio,
    z_index: placement.z_index,
    rotation: Number(placement.rotation ?? 0),
    only_if_presigned_false: placement.only_if_presigned_false ?? false,
  };
}

export function toWritePayload(placement: EditorPlacement): PlacementWrite {
  return behaviorOf(placement.kind).persistedAs === "field"
    ? toFieldPlacementWrite(placement)
    : toImagePlacementWrite(placement);
}
