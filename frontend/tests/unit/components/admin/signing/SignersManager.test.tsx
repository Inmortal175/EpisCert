import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listSigners: vi.fn(),
  createSigner: vi.fn(),
  deactivateSigner: vi.fn(),
  retrieveSigningSettings: vi.fn(),
  updateSigningSettings: vi.fn(),
}));

import { SignersManager } from "@/components/admin/signing/signers-manager";
import {
  createSigner,
  deactivateSigner,
  listSigners,
  retrieveSigningSettings,
  updateSigningSettings,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const listMock = listSigners as unknown as Mock;
const createMock = createSigner as unknown as Mock;
const deactivateMock = deactivateSigner as unknown as Mock;
const settingsMock = retrieveSigningSettings as unknown as Mock;
const updateMock = updateSigningSettings as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  listMock.mockResolvedValue([{ dni: "11111111", full_name: "Ana Pérez", active: true }]);
  settingsMock.mockResolvedValue({ signed_order_required: false });
});

describe("SignersManager", () => {
  it("lists the authorized signers", async () => {
    renderWithIntl(<SignersManager />);
    expect(await screen.findByText("Ana Pérez")).toBeInTheDocument();
    expect(screen.getByText("11111111")).toBeInTheDocument();
  });

  it("registers a signer", async () => {
    createMock.mockResolvedValue({ dni: "22222222", full_name: "Luis Ríos", active: true });
    renderWithIntl(<SignersManager />);
    await screen.findByText("Ana Pérez");

    fireEvent.change(screen.getByLabelText("DNI"), { target: { value: "22222222" } });
    fireEvent.change(screen.getByLabelText("Nombre completo"), { target: { value: "Luis Ríos" } });
    fireEvent.click(screen.getByRole("button", { name: "Registrar firmante" }));

    await waitFor(() =>
      expect(createMock).toHaveBeenCalledWith({ dni: "22222222", full_name: "Luis Ríos" }),
    );
  });

  it("rejects a malformed DNI without calling the API", async () => {
    renderWithIntl(<SignersManager />);
    await screen.findByText("Ana Pérez");
    fireEvent.change(screen.getByLabelText("DNI"), { target: { value: "123" } });
    fireEvent.change(screen.getByLabelText("Nombre completo"), { target: { value: "X" } });
    fireEvent.click(screen.getByRole("button", { name: "Registrar firmante" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("8 dígitos");
    expect(createMock).not.toHaveBeenCalled();
  });

  it("deactivates a signer", async () => {
    deactivateMock.mockResolvedValue(undefined);
    renderWithIntl(<SignersManager />);
    fireEvent.click(await screen.findByRole("button", { name: "Quitar a Ana Pérez" }));
    fireEvent.click(await screen.findByRole("button", { name: "Quitar firmante" }));
    await waitFor(() => expect(deactivateMock).toHaveBeenCalledWith("11111111"));
  });

  it("toggles the signed-order requirement", async () => {
    updateMock.mockResolvedValue({ signed_order_required: true });
    renderWithIntl(<SignersManager />);
    const toggle = await screen.findByRole("checkbox", { name: /Exigir orden firmada/ });
    expect(toggle).not.toBeChecked();
    fireEvent.click(toggle);
    await waitFor(() => expect(updateMock).toHaveBeenCalledWith(true));
  });
});
