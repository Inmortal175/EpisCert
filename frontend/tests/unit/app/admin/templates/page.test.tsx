import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listTemplates: vi.fn(),
  listCertificateTypes: vi.fn(),
  updateTemplate: vi.fn(),
}));

import TemplatesPage from "@/app/admin/templates/page";
import {
  listCertificateTypes,
  listTemplates,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const templatesMock = listTemplates as unknown as Mock;
const typesMock = listCertificateTypes as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("TemplatesPage", () => {
  it("renderiza plantillas con el nombre del tipo", async () => {
    templatesMock.mockResolvedValue({
      results: [
        { id: "t1", certificate_type_id: "c1", name: "Diploma", active: true },
      ],
      count: 1,
      total_pages: 1,
    });
    typesMock.mockResolvedValue({
      results: [{ id: "c1", code: "PY", name: "Python", active: true }],
      count: 1,
      total_pages: 1,
    });

    renderWithIntl(<TemplatesPage />);

    expect(await screen.findByText("Diploma")).toBeInTheDocument();
    expect(await screen.findByText("Python")).toBeInTheDocument();
  });
});
