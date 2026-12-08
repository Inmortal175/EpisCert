import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  markEnrollmentReady: vi.fn(),
  issueEnrollment: vi.fn(),
}));

import { IssuePanel } from "@/components/admin/enrollments/issue-panel";
import {
  issueEnrollment,
  markEnrollmentReady,
} from "@/lib/api/resources";
import { NextIntlClientProvider } from "next-intl";
import type { ReactElement } from "react";

import messages from "@/messages/es-PE.json";
import { renderWithIntl } from "@/tests/unit/test-utils";

const withIntl = (ui: ReactElement) => (
  <NextIntlClientProvider locale="es-PE" messages={messages}>
    {ui}
  </NextIntlClientProvider>
);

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

describe("IssuePanel — emisión asíncrona (RN-09.17)", () => {
  const counts = (issued: number, error = 0, total = 10) => ({
    total,
    pending: total - issued - error,
    issued,
    error,
    skipped: 0,
  });

  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("muestra 'Emisión en curso' con el avance y deshabilita emitir", () => {
    renderWithIntl(
      <IssuePanel enrollmentId="e1" status="issuing" counts={counts(3, 1)} />,
    );

    expect(screen.getByText("Emisión en curso")).toBeInTheDocument();
    expect(screen.getByText("4 de 10")).toBeInTheDocument();
    const bar = screen.getByRole("progressbar");
    expect(bar).toHaveAttribute("aria-valuenow", "4");
    expect(bar).toHaveAttribute("aria-valuemax", "10");
    expect(
      screen.getByRole("button", { name: "Emitir certificados" }),
    ).toBeDisabled();
  });

  it("al recibir 202 no muestra resultado y refresca la promoción", async () => {
    vi.useRealTimers();
    issueMock.mockResolvedValue({
      enrollment_id: "e1",
      status: "issuing",
      mode: "async",
      total: 150,
    });
    const onChanged = vi.fn();
    renderWithIntl(
      <IssuePanel enrollmentId="e1" status="ready" onChanged={onChanged} />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Emitir certificados" }));
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Emitir certificados" }),
    );

    await waitFor(() => expect(onChanged).toHaveBeenCalled());
    expect(screen.queryByText("Resultado de la emisión")).not.toBeInTheDocument();
  });

  it("consulta el avance cada 3 s mientras está emitiendo", () => {
    const onChanged = vi.fn();
    renderWithIntl(
      <IssuePanel
        enrollmentId="e1"
        status="issuing"
        counts={counts(0)}
        onChanged={onChanged}
      />,
    );

    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(onChanged).toHaveBeenCalledTimes(1);
    act(() => {
      vi.advanceTimersByTime(6000);
    });
    expect(onChanged).toHaveBeenCalledTimes(3);
  });

  it("deja de consultar cuando la promoción deja de estar emitiendo", () => {
    const onChanged = vi.fn();
    const { rerender } = renderWithIntl(
      <IssuePanel
        enrollmentId="e1"
        status="issuing"
        counts={counts(5)}
        onChanged={onChanged}
      />,
    );

    rerender(
      withIntl(
        <IssuePanel
          enrollmentId="e1"
          status="issued"
          counts={counts(10)}
          onChanged={onChanged}
        />,
      ),
    );
    act(() => {
      vi.advanceTimersByTime(9000);
    });

    expect(onChanged).not.toHaveBeenCalled();
  });

  it("al terminar muestra 'Emisión completada.'", () => {
    const { rerender } = renderWithIntl(
      <IssuePanel enrollmentId="e1" status="issuing" counts={counts(5)} />,
    );
    expect(screen.queryByText("Emisión completada.")).not.toBeInTheDocument();

    rerender(
      withIntl(<IssuePanel enrollmentId="e1" status="issued" counts={counts(10)} />),
    );

    expect(screen.getByText("Emisión completada.")).toBeInTheDocument();
  });

  it("sin avance en 2 minutos ofrece reanudar y reencola al pulsarlo", async () => {
    issueMock.mockResolvedValue({
      enrollment_id: "e1",
      status: "issuing",
      mode: "async",
      total: 10,
    });
    renderWithIntl(
      <IssuePanel enrollmentId="e1" status="issuing" counts={counts(3)} />,
    );
    expect(screen.queryByText("La emisión parece detenida")).not.toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(120_000);
    });

    expect(screen.getByText("La emisión parece detenida")).toBeInTheDocument();
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Reanudar" }));
    });
    expect(issueMock).toHaveBeenCalledWith("e1");
  });

  it("si hay avance reinicia la espera y no ofrece reanudar", () => {
    const { rerender } = renderWithIntl(
      <IssuePanel enrollmentId="e1" status="issuing" counts={counts(3)} />,
    );

    act(() => {
      vi.advanceTimersByTime(100_000);
    });
    rerender(
      withIntl(<IssuePanel enrollmentId="e1" status="issuing" counts={counts(4)} />),
    );
    act(() => {
      vi.advanceTimersByTime(100_000);
    });

    expect(screen.queryByText("La emisión parece detenida")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Reanudar" })).not.toBeInTheDocument();
  });

  // RN-09.15: un lote pequeño puede terminar antes del primer sondeo.
  it("confirma la emisión asíncrona que termina antes de verse en curso", async () => {
    vi.useRealTimers();
    issueMock.mockResolvedValue({ mode: "async", enrollment_id: "e1", total: 5 });
    const view = renderWithIntl(<IssuePanel enrollmentId="e1" status="ready" />);

    fireEvent.click(screen.getByRole("button", { name: "Emitir certificados" }));
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Emitir certificados" }),
    );
    await waitFor(() => expect(issueMock).toHaveBeenCalled());
    view.rerender(withIntl(<IssuePanel enrollmentId="e1" status="issued" />));

    expect(await screen.findByText("Emisión completada.")).toBeInTheDocument();
  });
});
