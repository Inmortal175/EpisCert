import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { renderWithIntl } from "@/tests/unit/test-utils";

const sendMock = vi.fn();

vi.mock("@/lib/api/resources", () => ({
  sendEnrollmentEmails: (...args: unknown[]) => sendMock(...args),
}));

import {
  SendEmailsButton,
  rateLimitedBody,
} from "@/components/admin/enrollments/send-emails-button";

async function confirmSend() {
  await userEvent.click(screen.getByRole("button", { name: "Enviar certificados" }));
  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));
}

const partialProblem = {
  title: "Límite de envío alcanzado",
  status: 429,
  code: "email_rate_limited",
  sent: 1,
  skipped: 0,
  errors: 0,
  deferred: 2,
  skipped_reasons: [],
  error_details: [],
  limit_window: "minute",
  retry_after: 42,
};

describe("SendEmailsButton: resultado parcial y motivos (RF-22, RNF-39)", () => {
  beforeEach(() => sendMock.mockReset());

  it("shows the reason for each error and the deferred count", async () => {
    sendMock.mockResolvedValue({
      sent: 1,
      skipped: 0,
      errors: 1,
      deferred: 2,
      skipped_reasons: [],
      limit_window: "minute",
      retry_after: 42,
      error_details: [
        { certificate_id: "c1", email: "ana@example.com", code: "pdf_unavailable", message: "x" },
      ],
    });
    renderWithIntl(<SendEmailsButton enrollmentId="e1" issuedCount={3} />);

    await confirmSend();

    expect(await screen.findByText(/ana@example\.com: El PDF del certificado no está disponible/)).toBeInTheDocument();
    expect(screen.getByText(/Pendientes por límite de envío: 2/)).toBeInTheDocument();
    expect(screen.getByText(/Puede volver a intentarlo en 42 segundos/)).toBeInTheDocument();
  });

  it("renders the partial result that the 429 body carries", async () => {
    // El cliente entrega el cuerpo del 429 (resultado parcial) con la misma forma que el backend.
    sendMock.mockResolvedValue(partialProblem);
    renderWithIntl(<SendEmailsButton enrollmentId="e1" issuedCount={3} />);

    await confirmSend();

    expect(await screen.findByText(/Pendientes por límite de envío: 2/)).toBeInTheDocument();
    expect(screen.getByText(/Enviados: 1/)).toBeInTheDocument();
  });
});

describe("rateLimitedBody: extracción del resultado parcial del 429", () => {
  it("returns the problem body for a 429 error", () => {
    const error = { status: 429, problem: partialProblem };
    expect(rateLimitedBody(error)).toEqual(partialProblem);
  });

  it("returns null for other statuses", () => {
    expect(rateLimitedBody({ status: 500, problem: partialProblem })).toBeNull();
  });

  it("returns null when there is no problem body", () => {
    expect(rateLimitedBody({ status: 429, problem: null })).toBeNull();
  });
});
