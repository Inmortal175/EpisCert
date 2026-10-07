import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "t1", versionId: "v1" }),
}));

vi.mock("next/dynamic", () => ({
  default: () => () => <div data-testid="pdf-canvas" />,
}));

vi.mock("react-konva", () => ({
  Group: ({ children }: { children?: React.ReactNode }) => <div>{children}</div>,
  Rect: () => <div />,
  Text: () => <span />,
  Transformer: () => <div />,
}));

vi.mock("@/lib/api/resources", () => ({
  getTemplateVersion: vi.fn(),
  getTemplate: vi.fn(),
  listFieldDefinitions: vi.fn(),
  listPlacements: vi.fn(),
}));

import TemplateEditorPage from "@/app/admin/templates/[id]/versions/[versionId]/page";
import {
  getTemplate,
  getTemplateVersion,
  listFieldDefinitions,
  listPlacements,
} from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

beforeEach(() => {
  vi.clearAllMocks();
  useTemplateEditorStore.getState().reset();
  vi.mocked(getTemplateVersion).mockResolvedValue({
    id: "v1",
    template_id: "t1",
    version: 1,
    page_count: 1,
    pdf_presigned: false,
    published_at: null,
  });
  vi.mocked(getTemplate).mockResolvedValue({
    id: "t1",
    certificate_type_id: "c1",
    name: "Plantilla",
    active: true,
  });
  vi.mocked(listFieldDefinitions).mockResolvedValue([]);
  vi.mocked(listPlacements).mockResolvedValue({
    field_placements: [],
    image_placements: [],
  });
});

describe("TemplateEditorPage", () => {
  it("renderiza el encabezado del editor", async () => {
    renderWithIntl(<TemplateEditorPage />);

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Editor de plantilla",
      }),
    ).toBeInTheDocument();
  });
});
