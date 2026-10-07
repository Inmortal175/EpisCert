import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  sendEnrollmentEmails: vi.fn(),
}));

import { SendEmailsButton } from "@/components/admin/enrollments/send-emails-button";
import { sendEnrollmentEmails } from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const sendMock = sendEnrollmentEmails as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  sendMock.mockResolvedValue({ sent: 1, skipped: 0, errors: 0 });
});

describe("SendEmailsButton", () => {
  it("renderiza el botón de envío", () => {
    renderWithIntl(<SendEmailsButton enrollmentId="e1" />);

    expect(
      screen.getByRole("button", { name: "Enviar certificados" }),
    ).toBeInTheDocument();
  });

  it("llama a la API al confirmar", async () => {
    renderWithIntl(<SendEmailsButton enrollmentId="e1" />);

    await userEvent.click(
      screen.getByRole("button", { name: "Enviar certificados" }),
    );
    const dialog = await screen.findByRole("alertdialog");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Enviar" }),
    );

    expect(sendMock).toHaveBeenCalledWith("e1", false);
  });
});
