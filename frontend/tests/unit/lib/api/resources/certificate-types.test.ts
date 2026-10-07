import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api-client", () => ({
  apiClient: { GET: vi.fn(), POST: vi.fn(), PATCH: vi.fn(), DELETE: vi.fn() },
}));

import { apiClient } from "@/lib/api-client";
import {
  createCertificateType,
  deactivateCertificateType,
  listCertificateTypes,
  retrieveCertificateType,
  updateCertificateType,
} from "@/lib/api/resources/certificate-types";

const getMock = apiClient.GET as unknown as ReturnType<typeof vi.fn>;
const postMock = apiClient.POST as unknown as ReturnType<typeof vi.fn>;
const patchMock = apiClient.PATCH as unknown as ReturnType<typeof vi.fn>;
const deleteMock = apiClient.DELETE as unknown as ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("certificate-types resource", () => {
  it("list envía paginación y filtro activo", async () => {
    getMock.mockResolvedValue({ data: { results: [] } });

    await listCertificateTypes({ page: 2, pageSize: 50, active: true });

    expect(getMock).toHaveBeenCalledWith("/certificate-types", {
      params: { query: { page: 2, page_size: 50, active: true } },
    });
  });

  it("retrieve consulta por id", async () => {
    getMock.mockResolvedValue({ data: { id: "abc" } });

    await retrieveCertificateType("abc");

    expect(getMock).toHaveBeenCalledWith("/certificate-types/{id}", {
      params: { path: { id: "abc" } },
    });
  });

  it("create hace POST con el body", async () => {
    const body = { code: "PY", name: "Python", active: true };
    postMock.mockResolvedValue({ data: { id: "1", ...body } });

    await createCertificateType(body);

    expect(postMock).toHaveBeenCalledWith("/certificate-types", { body });
  });

  it("update hace PATCH con el body", async () => {
    const body = { code: "PY", name: "Python", active: false };
    patchMock.mockResolvedValue({ data: { id: "1", ...body } });

    await updateCertificateType("1", body);

    expect(patchMock).toHaveBeenCalledWith("/certificate-types/{id}", {
      params: { path: { id: "1" } },
      body,
    });
  });

  it("deactivate hace DELETE por id", async () => {
    deleteMock.mockResolvedValue({ data: undefined });

    await deactivateCertificateType("1");

    expect(deleteMock).toHaveBeenCalledWith("/certificate-types/{id}", {
      params: { path: { id: "1" } },
    });
  });
});
