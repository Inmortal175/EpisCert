import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api-client", () => ({
  apiClient: { GET: vi.fn(), POST: vi.fn(), PATCH: vi.fn(), DELETE: vi.fn() },
}));

import { apiClient } from "@/lib/api-client";
import {
  createTemplateVersion,
  deleteTemplateVersion,
  fetchTemplateVersionPdf,
  getTemplateVersion,
  listTemplateVersions,
  previewTemplateVersion,
  publishTemplateVersion,
} from "@/lib/api/resources/template-versions";

const getMock = apiClient.GET as unknown as Mock;
const postMock = apiClient.POST as unknown as Mock;
const deleteMock = apiClient.DELETE as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("template-versions resource", () => {
  it("list consulta las versiones de la plantilla", async () => {
    getMock.mockResolvedValue({ data: [] });

    await listTemplateVersions("t1");

    expect(getMock).toHaveBeenCalledWith("/templates/{id}/versions", {
      params: { path: { id: "t1" } },
    });
  });

  it("fetchTemplateVersionPdf pide arrayBuffer", async () => {
    getMock.mockResolvedValue({ data: new ArrayBuffer(0) });

    await fetchTemplateVersionPdf("v1");

    expect(getMock).toHaveBeenCalledWith("/template-versions/{id}/pdf", {
      params: { path: { id: "v1" } },
      parseAs: "arrayBuffer",
    });
  });

  it("getTemplateVersion consulta por id", async () => {
    getMock.mockResolvedValue({ data: { id: "v1" } });

    await getTemplateVersion("v1");

    expect(getMock).toHaveBeenCalledWith("/template-versions/{id}", {
      params: { path: { id: "v1" } },
    });
  });

  it("previewTemplateVersion pide arrayBuffer con sample_data", async () => {
    postMock.mockResolvedValue({ data: new ArrayBuffer(0) });

    await previewTemplateVersion("v1", { nombre: "Juan" });

    expect(postMock).toHaveBeenCalledWith("/template-versions/{id}/preview", {
      params: { path: { id: "v1" } },
      body: { sample_data: { nombre: "Juan" } },
      parseAs: "arrayBuffer",
    });
  });

  it("create publica multipart con el pdf", async () => {
    postMock.mockResolvedValue({ data: { id: "v1" } });

    await createTemplateVersion("t1", new Blob(["pdf"]), true);

    const [path, init] = postMock.mock.calls[0] as [string, { params: unknown; body: unknown }];
    expect(path).toBe("/templates/{id}/versions");
    expect(init.params).toEqual({ path: { id: "t1" } });
    expect(init.body).toBeInstanceOf(FormData);
    expect((init.body as FormData).get("pdf_presigned")).toBe("true");
  });

  it("publish hace POST al endpoint de publicación", async () => {
    postMock.mockResolvedValue({ data: { id: "v1" } });

    await publishTemplateVersion("v1");

    expect(postMock).toHaveBeenCalledWith(
      "/template-versions/{id}/publish",
      { params: { path: { id: "v1" } } },
    );
  });

  it("delete elimina la versión", async () => {
    deleteMock.mockResolvedValue({ data: undefined });

    await deleteTemplateVersion("v1");

    expect(deleteMock).toHaveBeenCalledWith("/template-versions/{id}", {
      params: { path: { id: "v1" } },
    });
  });
});
