import { describe, expect, it } from "vitest";

import {
  alignCenterH,
  alignLeft,
  alignRight,
  snapToGrid,
} from "@/lib/editor/tools";

const box = { x_ratio: 0.1234, y_ratio: 0.4567, w_ratio: 0.3, h_ratio: 0.05 };

describe("editor tools (R3)", () => {
  it("snapToGrid redondea los ratios al paso indicado", () => {
    const snapped = snapToGrid(box, 0.01);

    expect(snapped.x_ratio).toBeCloseTo(0.12, 5);
    expect(snapped.y_ratio).toBeCloseTo(0.46, 5);
    expect(snapped.w_ratio).toBeCloseTo(0.3, 5);
  });

  it("alignLeft fija x_ratio en 0", () => {
    expect(alignLeft(box).x_ratio).toBe(0);
  });

  it("alignCenterH centra horizontalmente", () => {
    expect(alignCenterH(box).x_ratio).toBeCloseTo(0.35, 5);
  });

  it("alignRight alinea a la derecha", () => {
    expect(alignRight(box).x_ratio).toBeCloseTo(0.7, 5);
  });
});
