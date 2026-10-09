import { describe, expect, it } from "vitest";

import { toCsv } from "@/lib/csv";

describe("toCsv", () => {
  it("junta encabezados y filas con CRLF", () => {
    expect(toCsv(["a", "b"], [["1", "2"]])).toBe("a,b\r\n1,2");
  });

  it("escapa valores con comas entre comillas", () => {
    expect(toCsv(["x"], [["a,b"]])).toBe('x\r\n"a,b"');
  });

  it("dobla las comillas internas", () => {
    expect(toCsv(["x"], [['a"b']])).toBe('x\r\n"a""b"');
  });

  it("escapa saltos de línea", () => {
    expect(toCsv(["x"], [["a\r\nb"]])).toBe('x\r\n"a\r\nb"');
  });
});
