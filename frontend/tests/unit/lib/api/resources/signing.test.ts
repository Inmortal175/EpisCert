import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api-client", () => ({
  apiClient: { GET: vi.fn(), POST: vi.fn(), PUT: vi.fn(), DELETE: vi.fn() },
}));

import { apiClient } from "@/lib/api-client";
import {
  createIssuanceOrder,
  createSigner,
  deactivateSigner,
  issuanceOrderPdfUrl,
  listIssuanceOrders,
  listSigners,
  updateSigningSettings,
  uploadOrderSignature,
  voidIssuanceOrder,
} from "@/lib/api/resources/signing";

const getMock = apiClient.GET as unknown as ReturnType<typeof vi.fn>;
const postMock = apiClient.POST as unknown as ReturnType<typeof vi.fn>;
const putMock = apiClient.PUT as unknown as ReturnType<typeof vi.fn>;
const deleteMock = apiClient.DELETE as unknown as ReturnType<typeof vi.fn>;

beforeEach(() => vi.clearAllMocks());

describe("signing resource", () => {
  it("lists signers", async () => {
    getMock.mockResolvedValue({ data: [{ dni: "11111111" }] });
    expect(await listSigners()).toEqual([{ dni: "11111111" }]);
    expect(getMock).toHaveBeenCalledWith("/signers");
  });

  it("creates and deactivates a signer", async () => {
    postMock.mockResolvedValue({ data: { dni: "11111111" } });
    await createSigner({ dni: "11111111", full_name: "Ana" });
    expect(postMock).toHaveBeenCalledWith("/signers", {
      body: { dni: "11111111", full_name: "Ana" },
    });
    deleteMock.mockResolvedValue({});
    await deactivateSigner("11111111");
    expect(deleteMock).toHaveBeenCalledWith("/signers/{dni}", {
      params: { path: { dni: "11111111" } },
    });
  });

  it("lists orders of an enrollment", async () => {
    getMock.mockResolvedValue({ data: [] });
    await listIssuanceOrders("e1");
    expect(getMock).toHaveBeenCalledWith("/issuance-orders", {
      params: { query: { enrollment_id: "e1" } },
    });
  });

  it("creates an order with open slots when nobody is designated", async () => {
    postMock.mockResolvedValue({ data: { id: "o1" } });
    await createIssuanceOrder("e1", [null, null]);
    expect(postMock).toHaveBeenCalledWith("/issuance-orders", {
      body: { enrollment_id: "e1", slots: [{ role: "Firmante 1" }, { role: "Firmante 2" }] },
    });
  });

  it("reserves a slot for the designated signer", async () => {
    postMock.mockResolvedValue({ data: { id: "o1" } });
    await createIssuanceOrder("e1", ["12345678", null]);
    expect(postMock).toHaveBeenCalledWith("/issuance-orders", {
      body: {
        enrollment_id: "e1",
        slots: [{ role: "Firmante 1", designated_dni: "12345678" }, { role: "Firmante 2" }],
      },
    });
  });

  it("uploads a signed pdf as multipart", async () => {
    postMock.mockResolvedValue({ data: { id: "o1" } });
    const file = new File(["%PDF"], "firmado.pdf", { type: "application/pdf" });
    await uploadOrderSignature("o1", file);
    const call = postMock.mock.calls[0];
    expect(call[0]).toBe("/issuance-orders/{order_id}/signatures");
    expect(call[1].params).toEqual({ path: { order_id: "o1" } });
    expect((call[1].body as FormData).get("file")).toBeInstanceOf(File);
  });

  it("voids an order with a reason", async () => {
    postMock.mockResolvedValue({ data: { id: "o1" } });
    await voidIssuanceOrder("o1", "datos cambiados");
    expect(postMock).toHaveBeenCalledWith("/issuance-orders/{order_id}/void", {
      params: { path: { order_id: "o1" } },
      body: { reason: "datos cambiados" },
    });
  });

  it("updates the mode setting", async () => {
    putMock.mockResolvedValue({ data: { signed_order_required: true } });
    await updateSigningSettings(true);
    expect(putMock).toHaveBeenCalledWith("/signing-settings", {
      body: { signed_order_required: true },
    });
  });

  it("builds the pdf url", () => {
    expect(issuanceOrderPdfUrl("o1")).toMatch(/\/issuance-orders\/o1\/pdf$/);
  });
});
