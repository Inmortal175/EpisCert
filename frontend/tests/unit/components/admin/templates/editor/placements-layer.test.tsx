import { fireEvent, screen, act } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("react-konva", () => ({
  Group: ({ children }: { children?: React.ReactNode }) => <div>{children}</div>,
  Rect: () => <div data-testid="placement-rect" />,
  Text: ({ text }: { text?: string }) => (
    <span data-testid="placement-label">{text}</span>
  ),
  Transformer: () => <div data-testid="transformer" />,
}));

import { PlacementsLayer } from "@/components/admin/templates/editor/placements-layer";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { renderWithIntl } from "@/tests/unit/test-utils";

function seed(overrides: { readOnlyPlacements?: boolean } = {}) {
  useTemplateEditorStore.getState().initialize({
    templateVersionId: "v1",
    pdfSize: { width: 100, height: 200 },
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
        paragraph_format: undefined,
      },
    ],
  });
  void overrides;
}

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

describe("PlacementsLayer", () => {
  it("renderiza un rect por placement visible", () => {
    seed();
    renderWithIntl(
      <PlacementsLayer fieldLabels={{ f1: "nombre" }} />,
    );
    expect(screen.getAllByTestId("placement-rect")).toHaveLength(1);
  });

  it("muestra el texto del field_definition.key", () => {
    seed();
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);
    expect(screen.getByTestId("placement-label")).toHaveTextContent("nombre");
  });

  it("elimina el placement con la tecla Delete", () => {
    seed();
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);

    act(() => {
      useTemplateEditorStore.getState().select("k1");
    });
    fireEvent.keyDown(window, { key: "Delete" });

    expect(useTemplateEditorStore.getState().placements).toHaveLength(0);
  });

  it("no muestra Transformer en modo lectura", () => {
    seed();
    renderWithIntl(
      <PlacementsLayer fieldLabels={{ f1: "nombre" }} readOnly />,
    );
    expect(screen.queryByTestId("transformer")).not.toBeInTheDocument();
  });
});
