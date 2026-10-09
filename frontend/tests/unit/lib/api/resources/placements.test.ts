import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api-client", () => ({
  apiClient: { GET: vi.fn(), POST: vi.fn(), PATCH: vi.fn(), DELETE: vi.fn() },
}));

import { apiClient } from "@/lib/api-client";
import {
  createFieldPlacement,
  createImagePlacement,
  deletePlacement,
  listPlacements,
  updatePlacement,
} from "@/lib/api/resources/placements";

const getMock = apiClient.GET as unknown as Mock;
const postMock = apiClient.POST as unknown as Mock;
const patchMock = apiClient.PATCH as unknown as Mock;
const deleteMock = apiClient.DELETE as unknown as Mock;

const fieldPayload = {
  kind: "field" as const,
  field_definition_id: "f1",
  page: 1,
  x_ratio: 0.1,
  y_ratio: 0.2,
  w_ratio: 0.4,
  h_ratio: 0.05,
  z_index: 0,
  rotation: 0,
};

beforeEach(() => {
  vi.clearAllMocks();
});

describe("placements resource", () => {
  it("list devuelve el bundle", async () => {
    getMock.mockResolvedValue({ data: { field_placements: [] } });

    await listPlacements("v1");

    expect(getMock).toHaveBeenCalledWith(
      "/template-versions/{id}/placements",
      { params: { path: { id: "v1" } } },
    );
  });

  it("createFieldPlacement hace POST del payload", async () => {
    postMock.mockResolvedValue({ data: { id: "p1" } });

    await createFieldPlacement("v1", fieldPayload);

    expect(postMock).toHaveBeenCalledWith(
      "/template-versions/{id}/placements",
      { params: { path: { id: "v1" } }, body: fieldPayload },
    );
  });

  it("createImagePlacement hace POST del payload", async () => {
    postMock.mockResolvedValue({ data: { id: "p2" } });
    const imagePayload = {
      kind: "image" as const,
      asset_id: "a1",
      page: 1,
      x_ratio: 0.5,
      y_ratio: 0.5,
      w_ratio: 0.2,
      h_ratio: 0.2,
      z_index: 0,
      rotation: 0,
      only_if_presigned_false: false,
    };

    await createImagePlacement("v1", imagePayload);

    expect(postMock).toHaveBeenCalledWith(
      "/template-versions/{id}/placements",
      { params: { path: { id: "v1" } }, body: imagePayload },
    );
  });

  it("updatePlacement hace PATCH al placement", async () => {
    patchMock.mockResolvedValue({ data: { id: "p1" } });

    await updatePlacement("v1", "p1", { ...fieldPayload, x_ratio: 0.5 });

    expect(patchMock).toHaveBeenCalledWith(
      "/template-versions/{id}/placements/{placement_id}",
      {
        params: { path: { id: "v1", placement_id: "p1" } },
        body: { ...fieldPayload, x_ratio: 0.5 },
      },
    );
  });

  it("deletePlacement hace DELETE del placement", async () => {
    deleteMock.mockResolvedValue({ data: undefined });

    await deletePlacement("v1", "p1");

    expect(deleteMock).toHaveBeenCalledWith(
      "/template-versions/{id}/placements/{placement_id}",
      { params: { path: { id: "v1", placement_id: "p1" } } },
    );
  });
});
