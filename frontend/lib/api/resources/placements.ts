import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type PlacementBundle = components["schemas"]["PlacementBundle"];
export type FieldPlacementWrite = components["schemas"]["FieldPlacementWrite"];
export type ImagePlacementWrite =
  components["schemas"]["ImagePlacementWrite"];
export type FieldPlacementRead = components["schemas"]["FieldPlacementRead"];
export type ImagePlacementRead = components["schemas"]["ImagePlacementRead"];
export type PlacementWrite = FieldPlacementWrite | ImagePlacementWrite;
export type PlacementRead = FieldPlacementRead | ImagePlacementRead;
export type ParagraphFormat = components["schemas"]["ParagraphFormat"];

export async function listPlacements(
  templateVersionId: string,
): Promise<PlacementBundle> {
  const { data } = await apiClient.GET(
    "/template-versions/{id}/placements",
    { params: { path: { id: templateVersionId } } },
  );
  return data ?? { field_placements: [], image_placements: [] };
}

export async function createFieldPlacement(
  templateVersionId: string,
  payload: FieldPlacementWrite,
): Promise<FieldPlacementRead> {
  const { data } = await apiClient.POST(
    "/template-versions/{id}/placements",
    { params: { path: { id: templateVersionId } }, body: payload },
  );
  return data as FieldPlacementRead;
}

export async function createImagePlacement(
  templateVersionId: string,
  payload: ImagePlacementWrite,
): Promise<ImagePlacementRead> {
  const { data } = await apiClient.POST(
    "/template-versions/{id}/placements",
    { params: { path: { id: templateVersionId } }, body: payload },
  );
  return data as ImagePlacementRead;
}

export async function updatePlacement(
  templateVersionId: string,
  placementId: string,
  payload: PlacementWrite,
): Promise<PlacementRead> {
  const { data } = await apiClient.PATCH(
    "/template-versions/{id}/placements/{placement_id}",
    {
      params: { path: { id: templateVersionId, placement_id: placementId } },
      body: payload,
    },
  );
  return data as PlacementRead;
}

export async function deletePlacement(
  templateVersionId: string,
  placementId: string,
): Promise<void> {
  await apiClient.DELETE(
    "/template-versions/{id}/placements/{placement_id}",
    {
      params: { path: { id: templateVersionId, placement_id: placementId } },
    },
  );
}
