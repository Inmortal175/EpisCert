import { apiClient } from "@/lib/api-client";
import { apiBaseUrl } from "@/lib/config";
import type { components } from "@/lib/types";

export type Asset = components["schemas"]["AssetRead"];
export type AssetKind = components["schemas"]["AssetKind"];
export type AssetReadKind = components["schemas"]["AssetReadKind"];

type AssetWriteBody = {
  kind: AssetKind;
  file: string;
};

export async function listAssets(kind?: AssetKind): Promise<Asset[]> {
  const { data } = await apiClient.GET("/assets", { params: { query: { kind } } });
  return data ?? [];
}

export function assetContentUrl(id: string): string {
  return `${apiBaseUrl()}/assets/${id}/content`;
}

export async function uploadAsset(kind: AssetKind, file: File): Promise<Asset> {
  const formData = new FormData();
  formData.append("kind", kind);
  formData.append("file", file);
  const { data } = await apiClient.POST("/assets", {
    body: formData as unknown as AssetWriteBody,
  });
  return data as Asset;
}

export async function ensureQrAsset(): Promise<Asset> {
  const { data } = await apiClient.POST("/assets/qr", {});
  return data as Asset;
}
