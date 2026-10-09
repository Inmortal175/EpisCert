import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listFieldDefinitions: vi.fn(),
  addEnrollmentParticipant: vi.fn(),
}));

import { AddParticipantDialog } from "@/components/admin/enrollments/add-participant-dialog";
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
  ]);
});

describe("AddParticipantDialog", () => {
  it("abre el modal con el formulario de asistente", async () => {
    renderWithIntl(
      <AddParticipantDialog enrollmentId="e1" certificateTypeId="ct1" />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Agregar asistente" }));

    expect(await screen.findByLabelText(/DNI/)).toBeInTheDocument();
  });

  it("agrega el asistente y avisa al padre", async () => {
    addMock.mockResolvedValue({ id: "pe1", status: "pending" });
    const onAdded = vi.fn();

    renderWithIntl(
      <AddParticipantDialog
        enrollmentId="e1"
        certificateTypeId="ct1"
        onAdded={onAdded}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Agregar asistente" }));

    fireEvent.change(await screen.findByLabelText(/DNI/), {
      target: { value: "12345678" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Agregar participante" }),
    );

    await waitFor(() =>
      expect(addMock).toHaveBeenCalledWith("e1", { dni: "12345678" }),
    );
    await waitFor(() => expect(onAdded).toHaveBeenCalled());
  });
});
