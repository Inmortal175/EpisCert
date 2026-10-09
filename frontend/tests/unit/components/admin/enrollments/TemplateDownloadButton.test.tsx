import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listFieldDefinitions: vi.fn(),
  enrollmentTemplateUrl: (id: string) =>
    `/api/v1/enrollments/${id}/template.xlsx`,
}));

import { TemplateDownloadButton } from "@/components/admin/enrollments/template-download-button";
import { listFieldDefinitions } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const fieldsMock = listFieldDefinitions as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("TemplateDownloadButton", () => {
  it("enlaza la descarga cuando el tipo tiene campos", async () => {
    fieldsMock.mockResolvedValue([
      { id: "f1", key: "dni", label: "DNI", required: true },
    ]);

    renderWithIntl(
      <TemplateDownloadButton enrollmentId="e1" certificateTypeId="ct1" />,
    );

    const link = await screen.findByRole("link", {
      name: /Descargar plantilla/,
    });
    expect(link).toHaveAttribute(
      "href",
      "/api/v1/enrollments/e1/template.xlsx",
    );
  });

  it("se deshabilita cuando el tipo no tiene campos", async () => {
    fieldsMock.mockResolvedValue([]);

    renderWithIntl(
      <TemplateDownloadButton enrollmentId="e1" certificateTypeId="ct1" />,
    );

    const button = await screen.findByRole("button", {
      name: /Descargar plantilla/,
    });
    expect(button).toBeDisabled();
  });
});
