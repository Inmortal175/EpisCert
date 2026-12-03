import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "t1" }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn(), refresh: vi.fn() }),
  usePathname: () => "/admin/templates/t1",
}));

vi.mock("@/lib/api/resources", () => ({
  getTemplate: vi.fn(),
  listTemplateVersions: vi.fn(),
  deleteTemplateVersion: vi.fn(),
  fetchTemplateVersionPdf: vi.fn(),
  activateTemplateVersion: vi.fn(),
}));

import TemplateVersionsPage from "@/app/admin/templates/[id]/page";
import {
  activateTemplateVersion,
  getTemplate,
  listTemplateVersions,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const getTemplateMock = getTemplate as unknown as Mock;
const listMock = listTemplateVersions as unknown as Mock;
const activateMock = activateTemplateVersion as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  getTemplateMock.mockResolvedValue({ id: "t1", name: "Plantilla de prueba" });
});

describe("TemplateVersionsPage", () => {
  it("renderiza las versiones con su estado", async () => {
    listMock.mockResolvedValue([
      {
        id: "v1",
        template_id: "t1",
        version: 1,
        page_count: 1,
        pdf_presigned: false,
        published_at: "2026-01-01T00:00:00Z",
      },
      {
        id: "v2",
        template_id: "t1",
        version: 2,
        page_count: 1,
        pdf_presigned: false,
        published_at: null,
      },
    ]);

    renderWithIntl(<TemplateVersionsPage />);

    expect(await screen.findByText("v1")).toBeInTheDocument();
    expect(screen.getByText("Publicada")).toBeInTheDocument();
    expect(screen.getByText("Borrador")).toBeInTheDocument();
  });

  it("muestra el estado vacío", async () => {
    listMock.mockResolvedValue([]);

    renderWithIntl(<TemplateVersionsPage />);

    expect(await screen.findByText("No hay resultados.")).toBeInTheDocument();
  });

  it("ofrece crear una nueva versión", async () => {
    listMock.mockResolvedValue([]);

    renderWithIntl(<TemplateVersionsPage />);

    expect(
      await screen.findByRole("button", { name: "Nueva versión" }),
    ).toBeInTheDocument();
  });

  it("marca la versión vigente y permite volver a una anterior", async () => {
    listMock.mockResolvedValue([
      {
        id: "v1",
        template_id: "t1",
        version: 1,
        page_count: 1,
        pdf_presigned: false,
        published_at: "2026-01-01T00:00:00Z",
        is_active: false,
      },
      {
        id: "v2",
        template_id: "t1",
        version: 2,
        page_count: 1,
        pdf_presigned: false,
        published_at: "2026-02-01T00:00:00Z",
        is_active: true,
      },
    ]);
    activateMock.mockResolvedValue({});

    renderWithIntl(<TemplateVersionsPage />);

    await screen.findByText("v1");
    expect(screen.getByText("Vigente")).toBeInTheDocument();

    const buttons = screen.getAllByRole("button", {
      name: /Usar esta versión/,
    });
    expect(buttons).toHaveLength(1);
    fireEvent.click(buttons[0]);

    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Usar esta versión" }),
    );

    await waitFor(() => expect(activateMock).toHaveBeenCalledWith("v1"));
  });
});
