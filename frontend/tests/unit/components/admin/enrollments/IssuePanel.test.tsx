import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  markEnrollmentReady: vi.fn(),
  issueEnrollment: vi.fn(),
}));

import { IssuePanel } from "@/components/admin/enrollments/issue-panel";
import {
  issueEnrollment,
  markEnrollmentReady,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const markReadyMock = markEnrollmentReady as unknown as Mock;
const issueMock = issueEnrollment as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
});

describe("IssuePanel", () => {
  it("pide confirmación para marcar como lista", async () => {
    markReadyMock.mockResolvedValue({ status: "ready" });
    const onChanged = vi.fn();
    renderWithIntl(
      <IssuePanel enrollmentId="e1" status="draft" onChanged={onChanged} />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Marcar como lista" }));
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Marcar como lista" }),
    );

    await waitFor(() => expect(markReadyMock).toHaveBeenCalledWith("e1"));
    expect(onChanged).toHaveBeenCalled();
  });

  it("deshabilita emitir mientras no esté lista", () => {
    renderWithIntl(<IssuePanel enrollmentId="e1" status="draft" />);
    expect(
      screen.getByRole("button", { name: "Emitir certificados" }),
    ).toBeDisabled();
  });

  it("permite volver a marcar como lista cuando ya está emitida", () => {
    renderWithIntl(<IssuePanel enrollmentId="e1" status="issued" />);
    expect(
      screen.getByRole("button", { name: "Marcar como lista" }),
    ).not.toBeDisabled();
  });

  it("pide confirmación y emite mostrando el resultado", async () => {
    issueMock.mockResolvedValue({
      enrollment_id: "e1",
      issued: 2,
      errors: 0,
      skipped: 1,
      error_details: [],
    });
    renderWithIntl(<IssuePanel enrollmentId="e1" status="ready" />);

    fireEvent.click(screen.getByRole("button", { name: "Emitir certificados" }));
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Emitir certificados" }),
    );

    await waitFor(() => expect(issueMock).toHaveBeenCalledWith("e1"));
    await screen.findByText("Resultado de la emisión");
  });
});
