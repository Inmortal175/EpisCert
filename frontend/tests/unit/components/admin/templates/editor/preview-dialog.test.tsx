import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeAll, beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  previewTemplateVersion: vi.fn(),
}));

import { PreviewDialog } from "@/components/admin/templates/editor/preview-dialog";
import { ApiError } from "@/lib/api-client";
import { previewTemplateVersion } from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

const previewMock = previewTemplateVersion as unknown as Mock;

const fields = [
  {
    id: "f1",
    certificate_type_id: "c1",
    key: "nombre",
    label: "Nombre",
    source: "person" as const,
    data_type: "text" as const,
    required: true,
  },
];

beforeAll(() => {
  Object.defineProperty(URL, "createObjectURL", {
    writable: true,
    value: vi.fn(() => "blob:mock"),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    writable: true,
    value: vi.fn(),
  });
});

beforeEach(() => {
  vi.clearAllMocks();
  useTemplateEditorStore.getState().reset();
});

describe("PreviewDialog", () => {
  it("avisa que hay que guardar antes cuando hay cambios", async () => {
    useTemplateEditorStore.getState().addPlacement({
      kind: "field",
      page: 1,
      x_ratio: 0.1,
      y_ratio: 0.2,
      w_ratio: 0.4,
      h_ratio: 0.05,
      z_index: 0,
      field_definition_id: "f1",
    });
    renderWithIntl(<PreviewDialog templateVersionId="v1" fields={fields} />);

    await userEvent.click(screen.getByRole("button", { name: "Vista previa" }));

    expect(
      screen.getByText("Guarda los cambios antes de previsualizar."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Generar vista previa" }),
    ).toBeDisabled();
  });

  it("genera la vista previa y muestra el PDF", async () => {
    previewMock.mockResolvedValue(new ArrayBuffer(0));
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [],
    });
    renderWithIntl(<PreviewDialog templateVersionId="v1" fields={fields} />);

    await userEvent.click(screen.getByRole("button", { name: "Vista previa" }));
    await userEvent.click(
      screen.getByRole("button", { name: "Generar vista previa" }),
    );

    await waitFor(() => expect(previewMock).toHaveBeenCalledWith("v1", {}));
    expect(
      await screen.findByTitle("Vista previa"),
    ).toBeInTheDocument();
  });

  it("muestra error si falla la generación", async () => {
    previewMock.mockRejectedValue(
      new ApiError(500, { type: "about:blank", title: "Error", status: 500 }),
    );
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [],
    });
    renderWithIntl(<PreviewDialog templateVersionId="v1" fields={fields} />);

    await userEvent.click(screen.getByRole("button", { name: "Vista previa" }));
    await userEvent.click(
      screen.getByRole("button", { name: "Generar vista previa" }),
    );

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("alert")).toBeInTheDocument();
  });
});
