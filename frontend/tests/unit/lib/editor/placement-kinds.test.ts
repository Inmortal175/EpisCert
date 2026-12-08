import { describe, expect, it } from "vitest";

import {
  MIN_QR_SIDE_CM,
  behaviorOf,
  isQrTooSmall,
  qrBoxForSide,
  qrSideCm,
} from "@/lib/editor/placement-kinds";

// RN-06.13 / T-243: cada tipo de objeto del editor tiene su propio comportamiento.
const A4 = { width: 595, height: 842 };
const CM_TO_PT = 72 / 2.54;

describe("behaviorOf", () => {
  it("only_images_can_be_duplicated", () => {
    expect(behaviorOf("image").canDuplicate).toBe(true);
    expect(behaviorOf("field").canDuplicate).toBe(false);
    expect(behaviorOf("qr").canDuplicate).toBe(false);
  });

  it("qr_keeps_aspect_ratio_and_others_do_not", () => {
    expect(behaviorOf("qr").keepRatio).toBe(true);
    expect(behaviorOf("image").keepRatio).toBe(false);
    expect(behaviorOf("field").keepRatio).toBe(false);
  });

  it("qr_and_image_persist_as_image_placements", () => {
    expect(behaviorOf("qr").persistedAs).toBe("image");
    expect(behaviorOf("image").persistedAs).toBe("image");
    expect(behaviorOf("field").persistedAs).toBe("field");
  });

  it("each_kind_has_its_own_object_label", () => {
    expect(behaviorOf("qr").labelKey).toBe("objectQr");
    expect(behaviorOf("image").labelKey).toBe("objectImage");
    expect(behaviorOf("field").labelKey).toBe("objectField");
  });
});

describe("qr geometry", () => {
  it("qrBoxForSide_returns_a_square_in_pdf_points", () => {
    const box = qrBoxForSide(2.5, A4);
    const sidePt = 2.5 * CM_TO_PT;
    expect(box.w_ratio * A4.width).toBeCloseTo(sidePt, 1);
    expect(box.h_ratio * A4.height).toBeCloseTo(sidePt, 1);
  });

  it("qrSideCm_reads_the_side_from_the_width_ratio", () => {
    const box = qrBoxForSide(3, A4);
    expect(qrSideCm(box, A4)).toBeCloseTo(3, 2);
  });

  it("isQrTooSmall_warns_below_the_minimum_side", () => {
    expect(MIN_QR_SIDE_CM).toBe(2);
    expect(isQrTooSmall(qrBoxForSide(1.5, A4), A4)).toBe(true);
    expect(isQrTooSmall(qrBoxForSide(2, A4), A4)).toBe(false);
  });
});
