import { describe, expect, it } from "vitest";

import {
  fromFieldPlacementRead,
  fromImagePlacementRead,
  toFieldPlacementWrite,
  toWritePayload,
} from "@/lib/editor/payloads";
import { DEFAULT_PARAGRAPH_FORMAT } from "@/lib/validation";

describe("editor payloads", () => {
  it("mapea un FieldPlacementRead a EditorPlacement (números)", () => {
    const result = fromFieldPlacementRead({
      id: "p1",
      kind: "field",
      field_definition_id: "f1",
      page: 1,
      x_ratio: 0.1,
      y_ratio: 0.2,
      w_ratio: 0.4,
      h_ratio: 0.05,
      z_index: 0,
      rotation: 0,
      paragraph_format: {
        align: "left",
        valign: "top",
        font_family: "Helvetica",
        font_size_pt: 12,
        color_hex: "#000000",
        line_height: 1.2,
        overflow: "shrink",
        uppercase: false,
        bold: false,
        italic: false,
        underline: false,
        prefix: "",
        suffix: "",
        date_format: "dd/MM/yyyy",
      },
    });

    expect(result.key).toBe("p1");
    expect(result.kind).toBe("field");
    expect(result.x_ratio).toBe(0.1);
    expect(result.paragraph_format?.font_size_pt).toBe(12);
  });

  it("mapea un ImagePlacementRead", () => {
    const result = fromImagePlacementRead({
      id: "p2",
      kind: "image",
      asset_id: "a1",
      page: 1,
      x_ratio: 0.5,
      y_ratio: 0.5,
      w_ratio: 0.2,
      h_ratio: 0.2,
      z_index: 0,
      rotation: 0,
      only_if_presigned_false: false,
    });

    expect(result.kind).toBe("image");
    expect(result.asset_id).toBe("a1");
  });

  it("convierte a FieldPlacementWrite", () => {
    const payload = toFieldPlacementWrite({
      key: "k1",
      kind: "field",
      page: 1,
      x_ratio: 0.1,
      y_ratio: 0.2,
      w_ratio: 0.4,
      h_ratio: 0.05,
      z_index: 0,
      field_definition_id: "f1",
      paragraph_format: { ...DEFAULT_PARAGRAPH_FORMAT },
    });

    expect(payload.kind).toBe("field");
    expect(payload.field_definition_id).toBe("f1");
    expect(payload.x_ratio).toBe(0.1);
  });

  it("toWritePayload elige imagen para kind=image", () => {
    const payload = toWritePayload({
      key: "k2",
      kind: "image",
      page: 1,
      x_ratio: 0.5,
      y_ratio: 0.5,
      w_ratio: 0.2,
      h_ratio: 0.2,
      z_index: 0,
      asset_id: "a1",
    });

    expect(payload.kind).toBe("image");
  });
});

// RN-06.13 / T-243: el QR se lee como tipo propio y se persiste como imagen.
describe("payloads del QR", () => {
  const read = {
    id: "p9",
    kind: "image" as const,
    asset_id: "qr1",
    asset_kind: "qr" as const,
    page: 1,
    x_ratio: "0.7",
    y_ratio: "0.7",
    w_ratio: "0.1",
    h_ratio: "0.07",
    z_index: 2,
    rotation: "0",
    only_if_presigned_false: false,
  };

  it("fromImagePlacementRead mapea asset_kind=qr al tipo qr", () => {
    expect(fromImagePlacementRead(read as never).kind).toBe("qr");
  });

  it("fromImagePlacementRead mantiene image para otros assets", () => {
    expect(
      fromImagePlacementRead({ ...read, asset_kind: "signature" } as never).kind,
    ).toBe("image");
  });

  it("toWritePayload persiste el qr como image placement", () => {
    const placement = fromImagePlacementRead(read as never);
    const payload = toWritePayload(placement);
    expect(payload.kind).toBe("image");
    expect((payload as { asset_id: string }).asset_id).toBe("qr1");
  });
});
