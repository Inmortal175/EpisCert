import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listIssuanceOrders: vi.fn(),
  listSigners: vi.fn(),
  createIssuanceOrder: vi.fn(),
  uploadOrderSignature: vi.fn(),
  voidIssuanceOrder: vi.fn(),
  issuanceOrderPdfUrl: (id: string) => `/api/v1/issuance-orders/${id}/pdf`,
}));

import { ApiError } from "@/lib/api-client";
import { OrderPanel } from "@/components/admin/signing/order-panel";
import {
  createIssuanceOrder,
  listIssuanceOrders,
  listSigners,
  uploadOrderSignature,
  voidIssuanceOrder,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listIssuanceOrders as unknown as Mock;
const signersMock = listSigners as unknown as Mock;
const createMock = createIssuanceOrder as unknown as Mock;
const uploadMock = uploadOrderSignature as unknown as Mock;
const voidMock = voidIssuanceOrder as unknown as Mock;

const order = (over = {}) => ({
  id: "o1",
  code: "OE-2026-AB12",
  enrollment_id: "e1",
  state: "awaiting_signatures",
  participants_count: 30,
  required_signatures: 2,
  signed: 1,
  missing_slots: [2],
  slots: [
    { number: 1, role: "Director", designated_name: "Ana", signature: { signer_name: "Ana" } },
    { number: 2, role: "Decano", designated_name: "Luis", signature: null },
  ],
  ...over,
});

beforeEach(() => {
  vi.clearAllMocks();
  signersMock.mockResolvedValue([]);
});

describe("OrderPanel", () => {
  it("offers to create an order when there is none", async () => {
    listMock.mockResolvedValue([]);
    createMock.mockResolvedValue(order());
    renderWithIntl(<OrderPanel enrollmentId="e1" />);

    fireEvent.click(await screen.findByRole("button", { name: "Crear orden de emisión" }));

    await waitFor(() => expect(createMock).toHaveBeenCalledWith("e1", [null]));
    expect(await screen.findByText("OE-2026-AB12")).toBeInTheDocument();
  });

  it("lets the admin reserve each slot for a registered signer", async () => {
    listMock.mockResolvedValue([]);
    signersMock.mockResolvedValue([
      { dni: "12345678", full_name: "Ana Pérez", active: true },
      { dni: "87654321", full_name: "Luis Soto", active: true },
      { dni: "11111111", full_name: "Baja Antigua", active: false },
    ]);
    createMock.mockResolvedValue(order());
    renderWithIntl(<OrderPanel enrollmentId="e1" />);

    fireEvent.change(await screen.findByLabelText("Firmas requeridas"), { target: { value: "2" } });
    const first = await screen.findByLabelText("Firmante designado 1");
    expect(screen.queryByRole("option", { name: "Baja Antigua" })).not.toBeInTheDocument();
    fireEvent.change(first, { target: { value: "12345678" } });
    fireEvent.click(screen.getByRole("button", { name: "Crear orden de emisión" }));

    await waitFor(() => expect(createMock).toHaveBeenCalledWith("e1", ["12345678", null]));
  });

  it("still creates the order when the signers cannot be loaded", async () => {
    listMock.mockResolvedValue([]);
    signersMock.mockRejectedValue(new Error("boom"));
    createMock.mockResolvedValue(order());
    renderWithIntl(<OrderPanel enrollmentId="e1" />);

    fireEvent.click(await screen.findByRole("button", { name: "Crear orden de emisión" }));
    await waitFor(() => expect(createMock).toHaveBeenCalledWith("e1", [null]));
  });

  it("shows how many signatures are in", async () => {
    listMock.mockResolvedValue([order()]);
    renderWithIntl(<OrderPanel enrollmentId="e1" />);
    expect(await screen.findByText("1 de 2 firmas")).toBeInTheDocument();
    expect(screen.getByText("Esperando firmas")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Descargar PDF" })).toHaveAttribute(
      "href",
      "/api/v1/issuance-orders/o1/pdf",
    );
  });

  it("marks an authorized order", async () => {
    listMock.mockResolvedValue([order({ state: "authorized", signed: 2, missing_slots: [] })]);
    renderWithIntl(<OrderPanel enrollmentId="e1" />);
    expect(await screen.findByText("Autorizada")).toBeInTheDocument();
    expect(screen.queryByLabelText("PDF firmado")).not.toBeInTheDocument();
  });

  it("uploads a signed pdf and refreshes the order", async () => {
    listMock.mockResolvedValue([order()]);
    uploadMock.mockResolvedValue(order({ signed: 2, state: "authorized", missing_slots: [] }));
    renderWithIntl(<OrderPanel enrollmentId="e1" />);

    const input = await screen.findByLabelText("PDF firmado");
    const file = new File(["%PDF"], "firmado.pdf", { type: "application/pdf" });
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => expect(uploadMock).toHaveBeenCalledWith("o1", file));
    expect(await screen.findByText("Autorizada")).toBeInTheDocument();
  });

  it("shows the server error when the signature is rejected", async () => {
    listMock.mockResolvedValue([order()]);
    uploadMock.mockRejectedValue(
      new ApiError(422, { type: "about:blank", title: "x", status: 422, detail: "El firmante no está autorizado." }),
    );
    renderWithIntl(<OrderPanel enrollmentId="e1" />);

    const input = await screen.findByLabelText("PDF firmado");
    fireEvent.change(input, {
      target: { files: [new File(["x"], "f.pdf", { type: "application/pdf" })] },
    });
    expect(await screen.findByRole("alert")).toHaveTextContent("El firmante no está autorizado.");
  });

  it("voids an order only with a reason", async () => {
    listMock.mockResolvedValue([order()]);
    voidMock.mockResolvedValue(order({ state: "void" }));
    renderWithIntl(<OrderPanel enrollmentId="e1" />);

    fireEvent.click(await screen.findByRole("button", { name: "Anular orden" }));
    const confirm = await screen.findByRole("button", { name: "Confirmar anulación" });
    expect(confirm).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Motivo"), { target: { value: "datos cambiados" } });
    fireEvent.click(confirm);

    await waitFor(() => expect(voidMock).toHaveBeenCalledWith("o1", "datos cambiados"));
    expect(await screen.findByText("Anulada")).toBeInTheDocument();
  });
});

describe("Limitación de la firma digital (RN-26.31)", () => {
  it("avisa que los certificados no llevan firma digital propia", async () => {
    listMock.mockResolvedValue([]);

    renderWithIntl(<OrderPanel enrollmentId="e1" />);

    expect(await screen.findByRole("note")).toHaveTextContent(
      "los certificados no llevan firma digital propia",
    );
  });
});
