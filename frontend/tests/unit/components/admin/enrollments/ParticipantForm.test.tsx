import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listFieldDefinitions: vi.fn(),
  addEnrollmentParticipant: vi.fn(),
}));

import { ParticipantForm } from "@/components/admin/enrollments/participant-form";
import {
  addEnrollmentParticipant,
  listFieldDefinitions,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

const fieldsMock = listFieldDefinitions as unknown as Mock;
const addMock = addEnrollmentParticipant as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  fieldsMock.mockResolvedValue([
    {
      id: "f1",
      key: "dni",
      label: "DNI",
      source: "person",
      source_path: "dni",
      required: true,
    },
    {
      id: "f2",
      key: "nota",
      label: "Nota",
      source: "enrollment",
      source_path: "nota",
      required: true,
    },
  ]);
});

describe("ParticipantForm", () => {
  it("renderiza un campo por FieldDefinition", async () => {
    renderWithIntl(
      <ParticipantForm enrollmentId="e1" certificateTypeId="ct1" />,
    );
    expect(await screen.findByLabelText(/DNI/)).toBeInTheDocument();
    expect(screen.getByLabelText(/Nota/)).toBeInTheDocument();
  });

  it("envía los valores del participante", async () => {
    addMock.mockResolvedValue({ id: "pe1", status: "pending" });
    renderWithIntl(
      <ParticipantForm enrollmentId="e1" certificateTypeId="ct1" />,
    );

    fireEvent.change(await screen.findByLabelText(/DNI/), {
      target: { value: "12345678" },
    });
    fireEvent.change(screen.getByLabelText(/Nota/), {
      target: { value: "18" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Agregar participante" }),
    );

    await waitFor(() =>
      expect(addMock).toHaveBeenCalledWith("e1", {
        dni: "12345678",
        nota: "18",
      }),
    );
    await screen.findByText("Participante agregado correctamente.");
  });

  it("muestra un error si falla el alta", async () => {
    addMock.mockRejectedValue(new Error("boom"));
    renderWithIntl(
      <ParticipantForm enrollmentId="e1" certificateTypeId="ct1" />,
    );

    fireEvent.change(await screen.findByLabelText(/DNI/), {
      target: { value: "12345678" },
    });
    fireEvent.change(screen.getByLabelText(/Nota/), {
      target: { value: "18" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Agregar participante" }),
    );

    await waitFor(() => expect(addMock).toHaveBeenCalled());
    await screen.findByRole("alert");
  });

  it("muestra un mensaje cuando el tipo no tiene campos", async () => {
    fieldsMock.mockResolvedValue([]);
    renderWithIntl(
      <ParticipantForm enrollmentId="e1" certificateTypeId="ct1" />,
    );
    expect(
      await screen.findByText(/no tiene campos definidos/),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Agregar participante" }),
    ).not.toBeInTheDocument();
  });
});
