import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Pagination } from "@/components/data/pagination";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("Pagination", () => {
  it("deshabilita Anterior en la primera página", () => {
    renderWithIntl(
      <Pagination page={1} totalPages={3} onPageChange={vi.fn()} />,
    );

    expect(screen.getByRole("button", { name: "Anterior" })).toBeDisabled();
  });

  it("deshabilita Siguiente en la última página", () => {
    renderWithIntl(
      <Pagination page={3} totalPages={3} onPageChange={vi.fn()} />,
    );

    expect(screen.getByRole("button", { name: "Siguiente" })).toBeDisabled();
  });

  it("notifica el cambio de página", async () => {
    const onPageChange = vi.fn();
    renderWithIntl(
      <Pagination page={2} totalPages={3} onPageChange={onPageChange} />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Siguiente" }));

    expect(onPageChange).toHaveBeenCalledWith(3);
  });

  it("no muestra el selector de tamaño si no se provee", () => {
    renderWithIntl(
      <Pagination page={1} totalPages={3} onPageChange={vi.fn()} />,
    );

    expect(screen.queryByLabelText("Filas por página")).not.toBeInTheDocument();
  });

  it("muestra los tamaños de página 5, 10, 15, 20 y 100", () => {
    renderWithIntl(
      <Pagination
        page={1}
        totalPages={3}
        pageSize={20}
        onPageSizeChange={vi.fn()}
        onPageChange={vi.fn()}
      />,
    );

    const select = screen.getByLabelText("Filas por página");
    expect(
      within(select)
        .getAllByRole("option")
        .map((option) => option.textContent),
    ).toEqual(["5", "10", "15", "20", "100"]);
  });

  it("notifica el cambio de tamaño de página", async () => {
    const onPageSizeChange = vi.fn();
    renderWithIntl(
      <Pagination
        page={1}
        totalPages={3}
        pageSize={20}
        onPageSizeChange={onPageSizeChange}
        onPageChange={vi.fn()}
      />,
    );

    await userEvent.selectOptions(
      screen.getByLabelText("Filas por página"),
      "100",
    );

    expect(onPageSizeChange).toHaveBeenCalledWith(100);
  });
});
