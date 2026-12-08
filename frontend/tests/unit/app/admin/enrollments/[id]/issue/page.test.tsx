import { fireEvent, screen, waitFor } from "@testing-library/react";
import { useEffect } from "react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "e1" }),
}));

const mounts = vi.fn();

vi.mock("@/components/admin/enrollments/issue-panel", () => ({
  IssuePanel: function IssuePanelStub({ onChanged }: { onChanged: () => void }) {
    useEffect(() => mounts(), []);
    return (
      <button data-testid="issue-panel" onClick={onChanged}>
        refrescar
      </button>
    );
  },
}));

vi.mock("@/lib/api/resources", () => ({
  retrieveEnrollment: vi.fn(),
}));

import EnrollmentIssuePage from "@/app/admin/enrollments/[id]/issue/page";
import { retrieveEnrollment } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const retrieveMock = retrieveEnrollment as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  retrieveMock.mockResolvedValue({
    id: "e1",
    certificate_type_id: "ct1",
    name: "Promo",
    status: "ready",
    created_at: "2026-01-01T00:00:00Z",
  });
});

describe("EnrollmentIssuePage", () => {
  it("carga el panel de emisión", async () => {
    renderWithIntl(<EnrollmentIssuePage />);
    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Emitir certificados",
      }),
    ).toBeInTheDocument();
    expect(screen.getByTestId("issue-panel")).toBeInTheDocument();
  });

  // RN-09.15: el sondeo no puede desmontar el panel (pierde el estado).
  it("conserva el panel montado mientras refresca", async () => {
    renderWithIntl(<EnrollmentIssuePage />);
    const panel = await screen.findByTestId("issue-panel");
    retrieveMock.mockReturnValue(new Promise(() => {})); // refresco en vuelo
    fireEvent.click(panel);

    await waitFor(() => expect(retrieveMock).toHaveBeenCalledTimes(2));
    expect(screen.getByTestId("issue-panel")).toBeInTheDocument();
    expect(mounts).toHaveBeenCalledTimes(1);
  });
});
