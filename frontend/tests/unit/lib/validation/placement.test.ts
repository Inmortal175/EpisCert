import { describe, expect, it } from "vitest";

import {
  FONT_FAMILIES,
  paragraphFormatSchema,
  placementBaseSchema,
} from "@/lib/validation/placement";

const basePlacement = {
  page: 1,
  x_ratio: 0.1,
  y_ratio: 0.2,
  w_ratio: 0.4,
  h_ratio: 0.05,
  z_index: 0,
};

describe("paragraphFormatSchema", () => {
  it("acepta un formato válido y aplica defaults", () => {
    const result = paragraphFormatSchema.safeParse({});
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.font_family).toBe("Helvetica");
      expect(result.data.font_size_pt).toBe(12);
      expect(result.data.line_height).toBe(1.2);
    }
  });

  it("rechaza font_family fuera de la whitelist", () => {
    const result = paragraphFormatSchema.safeParse({ font_family: "Comic Sans" });
    expect(result.success).toBe(false);
  });

  it("acepta todas las fuentes de la whitelist", () => {
    for (const font of FONT_FAMILIES) {
      expect(paragraphFormatSchema.safeParse({ font_family: font }).success).toBe(
        true,
      );
    }
  });

  it("rechaza color_hex inválido", () => {
    expect(paragraphFormatSchema.safeParse({ color_hex: "red" }).success).toBe(
      false,
    );
  });

  it("rechaza font_size_pt fuera de rango", () => {
    expect(paragraphFormatSchema.safeParse({ font_size_pt: 200 }).success).toBe(
      false,
    );
    expect(paragraphFormatSchema.safeParse({ font_size_pt: 2 }).success).toBe(
      false,
    );
  });
});

describe("placementBaseSchema", () => {
  it("acepta un placement dentro del lienzo", () => {
    expect(placementBaseSchema.safeParse(basePlacement).success).toBe(true);
  });

  it("rechaza ratios fuera de [0,1]", () => {
    expect(
      placementBaseSchema.safeParse({ ...basePlacement, x_ratio: 1.2 }).success,
    ).toBe(false);
  });

  it("rechaza x_ratio + w_ratio > 1", () => {
    const result = placementBaseSchema.safeParse({
      ...basePlacement,
      x_ratio: 0.8,
      w_ratio: 0.3,
    });
    expect(result.success).toBe(false);
  });

  it("rechaza y_ratio + h_ratio > 1", () => {
    const result = placementBaseSchema.safeParse({
      ...basePlacement,
      y_ratio: 0.9,
      h_ratio: 0.2,
    });
    expect(result.success).toBe(false);
  });
});
