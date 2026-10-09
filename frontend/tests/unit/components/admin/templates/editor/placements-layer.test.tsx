import { fireEvent, screen, act } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("react-konva", () => ({
  Group: ({ children }: { children?: React.ReactNode }) => <div>{children}</div>,
  Rect: () => <div data-testid="placement-rect" />,
  Image: () => <div data-testid="placement-image" />,
  Text: (props: {
    text?: string;
    fontSize?: number;
    fill?: string;
    align?: string;
    verticalAlign?: string;
    fontStyle?: string;
    textDecoration?: string;
  }) => (
    <span
      data-testid="placement-label"
      data-fontsize={props.fontSize}
      data-fill={props.fill}
      data-align={props.align}
      data-valign={props.verticalAlign}
      data-fontstyle={props.fontStyle}
      data-underline={props.textDecoration}
    >
      {props.text}
    </span>
  ),
  Transformer: () => <div data-testid="transformer" />,
}));

vi.mock("@/lib/api/resources", () => ({
  assetContentUrl: (id: string) => `/api/v1/assets/${id}/content`,
}));

import { PlacementsLayer } from "@/components/admin/templates/editor/placements-layer";
import {
  useTemplateEditorStore,
  type EditorPlacement,
} from "@/lib/stores/template-editor-store";
import {
  DEFAULT_PARAGRAPH_FORMAT,
  type ParagraphFormatValues,
} from "@/lib/validation";
import { renderWithIntl } from "@/tests/unit/test-utils";

function fieldPlacement(
  paragraphFormat?: Partial<ParagraphFormatValues>,
): EditorPlacement {
  return {
    key: "k1",
    id: "p1",
    kind: "field" as const,
    page: 1,
    x_ratio: 0.1,
    y_ratio: 0.2,
    w_ratio: 0.4,
    h_ratio: 0.05,
    z_index: 0,
    field_definition_id: "f1",
    paragraph_format:
      paragraphFormat === undefined
        ? undefined
        : { ...DEFAULT_PARAGRAPH_FORMAT, ...paragraphFormat },
  };
}

function imagePlacement(): EditorPlacement {
  return {
    key: "k2",
    id: "p2",
    kind: "image" as const,
    page: 1,
    x_ratio: 0.1,
    y_ratio: 0.2,
    w_ratio: 0.4,
    h_ratio: 0.05,
    z_index: 0,
    asset_id: "a1",
  };
}

function seed(placements: EditorPlacement[] = [fieldPlacement()]) {
  useTemplateEditorStore.getState().initialize({
    templateVersionId: "v1",
    pdfSize: { width: 100, height: 200 },
    placements,
  });
}

const label = () => screen.getByTestId("placement-label");

beforeEach(() => {
  useTemplateEditorStore.getState().reset();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PlacementsLayer", () => {
  it("renderiza un rect por placement visible", () => {
    seed();
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);
    expect(screen.getAllByTestId("placement-rect")).toHaveLength(1);
  });

  it("muestra el texto del field_definition.key", () => {
    seed();
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);
    expect(label()).toHaveTextContent("nombre");
  });

  it("aplica tamaño y color del paragraph_format en vivo", () => {
    seed([fieldPlacement({ font_size_pt: 24, color_hex: "#ff0000" })]);
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);

    expect(label()).toHaveAttribute("data-fontsize", "24");
    expect(label()).toHaveAttribute("data-fill", "#ff0000");
  });

  it("aplica alineación, valign, negrita, cursiva y subrayado en vivo", () => {
    seed([
      fieldPlacement({
        align: "justify",
        valign: "bottom",
        bold: true,
        italic: true,
        underline: true,
      }),
    ]);
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);

    expect(label()).toHaveAttribute("data-align", "justify");
    expect(label()).toHaveAttribute("data-valign", "bottom");
    expect(label()).toHaveAttribute("data-underline", "underline");
    const fontStyle = label().getAttribute("data-fontstyle") ?? "";
    expect(fontStyle).toContain("bold");
    expect(fontStyle).toContain("italic");
  });

  it("aplica mayúsculas y prefijo/sufijo en vivo", () => {
    seed([fieldPlacement({ uppercase: true, prefix: "Sr. ", suffix: "!" })]);
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);

    expect(label()).toHaveTextContent("SR. NOMBRE!");
  });

  it("usa un formato por defecto cuando el placement no trae paragraph_format", () => {
    seed([fieldPlacement()]);
    renderWithIntl(<PlacementsLayer fieldLabels={{ f1: "nombre" }} />);

    expect(label()).toHaveAttribute(
      "data-fontsize",
      String(DEFAULT_PARAGRAPH_FORMAT.font_size_pt),
    );
    expect(label()).toHaveAttribute(
      "data-fill",
      DEFAULT_PARAGRAPH_FORMAT.color_hex,
    );
  });

  it("renderiza la imagen del asset cuando carga (p. ej. QR)", async () => {
    class FakeImage {
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;
      crossOrigin = "";
      set src(_value: string) {
        queueMicrotask(() => this.onload?.());
      }
    }
    vi.stubGlobal("Image", FakeImage as unknown as typeof Image);

    seed([imagePlacement()]);
    renderWithIntl(<PlacementsLayer fieldLabels={{}} />);

    expect(await screen.findByTestId("placement-image")).toBeInTheDocument();
    expect(screen.queryByTestId("placement-label")).not.toBeInTheDocument();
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
