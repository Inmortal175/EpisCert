import { screen } from "@testing-library/react";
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
});
