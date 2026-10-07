import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  createFieldPlacement: vi.fn(),
  createImagePlacement: vi.fn(),
  deletePlacement: vi.fn(),
  updatePlacement: vi.fn(),
}));

import { SaveButton } from "@/components/admin/templates/editor/save-button";
import {
  createFieldPlacement,
  deletePlacement,
} from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

const createMock = createFieldPlacement as unknown as Mock;
const deleteMock = deletePlacement as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  useTemplateEditorStore.getState().reset();
});

describe("SaveButton", () => {
  it("está deshabilitado si no hay cambios", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [],
    });

    renderWithIntl(<SaveButton templateVersionId="v1" />);

    expect(screen.getByRole("button", { name: "Guardar" })).toBeDisabled();
  });

  it("crea los placements nuevos y marca guardado", async () => {
    createMock.mockResolvedValue({ id: "p1" });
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

    renderWithIntl(<SaveButton templateVersionId="v1" />);
    await userEvent.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(createMock).toHaveBeenCalledTimes(1));
    await waitFor(() =>
      expect(useTemplateEditorStore.getState().dirty).toBe(false),
    );
    expect(useTemplateEditorStore.getState().placements[0].id).toBe("p1");
  });

  it("elimina los placements removidos", async () => {
    deleteMock.mockResolvedValue(undefined);
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [
        {
          key: "k1",
          id: "p1",
          kind: "field",
          page: 1,
          x_ratio: 0.1,
          y_ratio: 0.2,
          w_ratio: 0.4,
          h_ratio: 0.05,
          z_index: 0,
          field_definition_id: "f1",
        },
      ],
    });
    useTemplateEditorStore.getState().removePlacement("k1");

    renderWithIntl(<SaveButton templateVersionId="v1" />);
    await userEvent.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(deleteMock).toHaveBeenCalledWith("v1", "p1"));
  });
});
