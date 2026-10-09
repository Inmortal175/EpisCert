import { describe, expect, it } from "vitest";

import {
  filterCertificates,
  uniqueTypes,
  type CertificateSummary,
} from "@/lib/public/certificates";

function certificate(overrides: Partial<CertificateSummary> = {}): CertificateSummary {
  return {
    certificate_type_name: "Curso Python",
    certificate_code: "CERT-1",
    issued_at: "2026-01-01T00:00:00Z",
    status: "issued",
    token: "tok-1",
    ...overrides,
  };
}

describe("filterCertificates", () => {
  it("filtra por estado revocado", () => {
    const list = [
      certificate(),
      certificate({ token: "tok-2", status: "revoked" }),
    ];

    const result = filterCertificates(list, { status: "revoked", type: "all" });

    expect(result).toHaveLength(1);
    expect(result[0].token).toBe("tok-2");
  });

  it("filtra por tipo", () => {
    const list = [
      certificate(),
      certificate({ token: "tok-2", certificate_type_name: "Curso Java" }),
    ];

    const result = filterCertificates(list, {
      status: "all",
      type: "Curso Java",
    });

    expect(result).toHaveLength(1);
    expect(result[0].certificate_type_name).toBe("Curso Java");
  });

  it("devuelve todo cuando los filtros son 'all'", () => {
    const list = [certificate(), certificate({ token: "tok-2" })];

    expect(filterCertificates(list, { status: "all", type: "all" })).toHaveLength(
      2,
    );
  });
});

describe("uniqueTypes", () => {
  it("devuelve los tipos únicos ordenados", () => {
    const list = [
      certificate(),
      certificate({ certificate_type_name: "Curso Java" }),
      certificate(),
    ];

    expect(uniqueTypes(list)).toEqual(["Curso Java", "Curso Python"]);
  });
});
