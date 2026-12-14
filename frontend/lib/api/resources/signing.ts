import { apiClient } from "@/lib/api-client";
import { apiBaseUrl } from "@/lib/config";
import type { components } from "@/lib/types";

export type Signer = components["schemas"]["Signer"];
export type SignerCreate = components["schemas"]["SignerCreate"];
export type IssuanceOrder = components["schemas"]["IssuanceOrder"];
export type SigningSettings = components["schemas"]["SigningSettings"];

type SignatureUploadBody = { file: string };

export async function listSigners(): Promise<Signer[]> {
  const { data } = await apiClient.GET("/signers");
  return data ?? [];
}

export async function createSigner(body: SignerCreate): Promise<Signer> {
  const { data } = await apiClient.POST("/signers", { body });
  return data as Signer;
}

export async function deactivateSigner(dni: string): Promise<void> {
  await apiClient.DELETE("/signers/{dni}", { params: { path: { dni } } });
}

export async function listIssuanceOrders(
  enrollmentId: string,
): Promise<IssuanceOrder[]> {
  const { data } = await apiClient.GET("/issuance-orders", {
    params: { query: { enrollment_id: enrollmentId } },
  });
  return data ?? [];
}

/**
 * Crea la orden con un espacio por elemento de `designated` (1–4). Un DNI reserva el espacio
 * para ese firmante; `null` lo deja abierto a cualquier firmante registrado.
 */
export async function createIssuanceOrder(
  enrollmentId: string,
  designated: ReadonlyArray<string | null>,
): Promise<IssuanceOrder> {
  const slots = designated.map((dni, index) => ({
    role: `Firmante ${index + 1}`,
    ...(dni ? { designated_dni: dni } : {}),
  }));
  const { data } = await apiClient.POST("/issuance-orders", {
    body: { enrollment_id: enrollmentId, slots },
  });
  return data as IssuanceOrder;
}

export function issuanceOrderPdfUrl(orderId: string): string {
  return `${apiBaseUrl()}/issuance-orders/${orderId}/pdf`;
}

export async function uploadOrderSignature(
  orderId: string,
  file: File,
): Promise<IssuanceOrder> {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await apiClient.POST(
    "/issuance-orders/{order_id}/signatures",
    {
      params: { path: { order_id: orderId } },
      body: formData as unknown as SignatureUploadBody,
    },
  );
  return data as IssuanceOrder;
}

export async function voidIssuanceOrder(
  orderId: string,
  reason: string,
): Promise<IssuanceOrder> {
  const { data } = await apiClient.POST("/issuance-orders/{order_id}/void", {
    params: { path: { order_id: orderId } },
    body: { reason },
  });
  return data as IssuanceOrder;
}

export async function retrieveSigningSettings(): Promise<SigningSettings> {
  const { data } = await apiClient.GET("/signing-settings");
  return data as SigningSettings;
}

export async function updateSigningSettings(
  signedOrderRequired: boolean,
): Promise<SigningSettings> {
  const { data } = await apiClient.PUT("/signing-settings", {
    body: { signed_order_required: signedOrderRequired },
  });
  return data as SigningSettings;
}
