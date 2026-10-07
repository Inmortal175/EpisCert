import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  publishTemplateVersion: vi.fn(),
}));

import { PublishButton } from "@/components/admin/templates/editor/publish-button";
import { ApiError } from "@/lib/api-client";
import { publishTemplateVersion } from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

const publishMock = publishTemplateVersion as unknown as Mock;

function seedPlacement() {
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
}

beforeEach(() => {
  vi.clearAllMocks();
  useTemplateEditorStore.getState().reset();
});

describe("PublishButton", () => {
  it("está deshabilitado sin placements y sin cambios", () => {
    useTemplateEditorStore.getState().initialize({
      templateVersionId: "v1",
      placements: [],
    });
    renderWithIntl(
      <PublishButton templateVersionId="v1" onPublished={vi.fn()} />,
    );
    expect(screen.getByRole("button", { name: "Publicar" })).toBeDisabled();
  });

  it("publica y notifica al terminar", async () => {
    publishMock.mockResolvedValue({ id: "v1" });
    seedPlacement();
    const onPublished = vi.fn();

    renderWithIntl(
      <PublishButton templateVersionId="v1" onPublished={onPublished} />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Publicar" }));
    const dialog = await screen.findByRole("alertdialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Publicar" }));

    await waitFor(() => expect(publishMock).toHaveBeenCalledWith("v1"));
    await waitFor(() => expect(onPublished).toHaveBeenCalledTimes(1));
  });

  it("mapea el error template_has_no_placements", async () => {
    publishMock.mockRejectedValue(
      new ApiError(409, {
        type: "about:blank",
        title: "Conflicto",
        status: 409,
        code: "template_has_no_placements",
      }),
    );
    seedPlacement();

    renderWithIntl(
      <PublishButton templateVersionId="v1" onPublished={vi.fn()} />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Publicar" }));
    const dialog = await screen.findByRole("alertdialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Publicar" }));

    expect(
      await screen.findByText("La plantilla no tiene placements."),
    ).toBeInTheDocument();
  });
});
