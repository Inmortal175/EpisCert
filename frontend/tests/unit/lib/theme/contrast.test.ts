import { describe, it, expect } from "vitest";
import {
  getRelativeLuminance,
  shouldUseWhiteText,
  getForegroundColor,
} from "@/lib/theme/contrast";

describe("contrast.ts", () => {
  describe("getRelativeLuminance", () => {
    it("retorna ~0 para negro", () => {
      const lum = getRelativeLuminance("#000000");
      expect(lum).toBeCloseTo(0, 2);
    });

    it("retorna ~1 para blanco", () => {
      const lum = getRelativeLuminance("#ffffff");
      expect(lum).toBeCloseTo(1, 2);
    });

    it("retorna valor entre 0 y 1 para color intermedio", () => {
      const lum = getRelativeLuminance("#2563eb"); // azul Tailwind default
      expect(lum).toBeGreaterThan(0);
      expect(lum).toBeLessThan(1);
    });

    it("lanza error para hex inválido", () => {
      expect(() => getRelativeLuminance("not-a-hex")).toThrow();
      expect(() => getRelativeLuminance("#fff")).toThrow(); // Muy corto
    });
  });

  describe("shouldUseWhiteText", () => {
    it("retorna true para colores oscuros (negro)", () => {
      expect(shouldUseWhiteText("#000000")).toBe(true);
    });

    it("retorna false para colores claros (blanco)", () => {
      expect(shouldUseWhiteText("#ffffff")).toBe(false);
    });

    it("retorna true para azul oscuro", () => {
      expect(shouldUseWhiteText("#003087")).toBe(true);
    });

    it("retorna false para azul claro", () => {
      expect(shouldUseWhiteText("#87ceeb")).toBe(false);
    });

    it("retorna true para rojo oscuro", () => {
      expect(shouldUseWhiteText("#8b0000")).toBe(true);
    });

    it("retorna false para rojo claro", () => {
      expect(shouldUseWhiteText("#ff6b6b")).toBe(false);
    });
  });

  describe("getForegroundColor", () => {
    it("retorna blanco para colores oscuros", () => {
      expect(getForegroundColor("#000000")).toBe("#ffffff");
    });

    it("retorna negro para colores claros", () => {
      expect(getForegroundColor("#ffffff")).toBe("#000000");
    });

    it("retorna blanco para azul default (2563eb)", () => {
      const fg = getForegroundColor("#2563eb");
      expect(fg).toBe("#ffffff");
    });
  });
});
