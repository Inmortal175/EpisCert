import { describe, expect, it } from "vitest";

import {
  alignCenterH,
  alignLeft,
  alignRight,
  snapToGrid,
  snapToObjects,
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

  it("snapToObjects alinea el borde izquierdo con otro objeto", () => {
    const other = {
      x_ratio: 0.125,
      y_ratio: 0.8,
      w_ratio: 0.2,
      h_ratio: 0.05,
    };
    const snapped = snapToObjects(box, [other]);
    expect(snapped.x_ratio).toBeCloseTo(0.125, 5);
  });

  it("snapToObjects no ajusta si está lejos", () => {
    const other = {
      x_ratio: 0.9,
      y_ratio: 0.9,
      w_ratio: 0.05,
      h_ratio: 0.05,
    };
    const snapped = snapToObjects(box, [other]);
    expect(snapped.x_ratio).toBeCloseTo(box.x_ratio, 5);
  });
});
