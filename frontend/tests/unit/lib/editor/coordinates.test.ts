import { describe, expect, it } from "vitest";

import {
  boxToKonva,
  konvaToBox,
  pixelToRatio,
  ratioToPixel,
  roundRatio,
} from "@/lib/editor/coordinates";

describe("coordinates", () => {
  it("roundRatio redondea a 5 decimales", () => {
    expect(roundRatio(0.123456789)).toBe(0.12346);
    expect(roundRatio(1)).toBe(1);
  });

  it("pixelToRatio convierte y redondea", () => {
    expect(pixelToRatio(50, 200)).toBe(0.25);
    expect(pixelToRatio(10, 300)).toBe(0.03333);
  });

  it("pixelToRatio devuelve 0 si el total es 0", () => {
    expect(pixelToRatio(10, 0)).toBe(0);
  });

  it("ratioToPixel es inverso de pixelToRatio", () => {
    expect(ratioToPixel(0.25, 200)).toBe(50);
  });

  it("boxToKonva convierte ratios a px con zoom", () => {
    const box = { x_ratio: 0.1, y_ratio: 0.2, w_ratio: 0.4, h_ratio: 0.05 };
    expect(boxToKonva(box, { width: 200, height: 400 }, 2)).toEqual({
      x: 40,
      y: 160,
      width: 160,
      height: 40,
    });
  });

  it("konvaToBox convierte px a ratios con zoom", () => {
    const box = { x: 40, y: 160, width: 160, height: 40 };
    expect(konvaToBox(box, { width: 200, height: 400 }, 2)).toEqual({
      x_ratio: 0.1,
      y_ratio: 0.2,
      w_ratio: 0.4,
      h_ratio: 0.05,
    });
  });

  it("round-trip boxToKonva -> konvaToBox preserva ratios", () => {
    const size = { width: 612, height: 792 };
    const box = { x_ratio: 0.12345, y_ratio: 0.54321, w_ratio: 0.3, h_ratio: 0.08 };
    expect(konvaToBox(boxToKonva(box, size), size)).toEqual(box);
  });
});
