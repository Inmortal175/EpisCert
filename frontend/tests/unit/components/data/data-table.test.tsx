import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DataTable, type Column } from "@/components/data/data-table";
import { renderWithIntl } from "@/tests/unit/test-utils";

interface Row {
  id: string;
  name: string;
}

const columns: Column<Row>[] = [
  { key: "name", header: "Nombre", cell: (row) => row.name },
];

describe("DataTable", () => {
  it("renderiza una fila por registro", () => {
    renderWithIntl(
      <DataTable
        columns={columns}
        rows={[
          { id: "1", name: "Python" },
          { id: "2", name: "Java" },
        ]}
        getRowKey={(row) => row.id}
      />,
    );

    expect(screen.getByText("Python")).toBeInTheDocument();
    expect(screen.getByText("Java")).toBeInTheDocument();
  });

  it("muestra el estado vacío sin filas", () => {
    renderWithIntl(
      <DataTable columns={columns} rows={[]} getRowKey={(row) => row.id} />,
    );

    expect(screen.getByText("No hay resultados.")).toBeInTheDocument();
  });

  it("muestra el estado de carga", () => {
    renderWithIntl(
      <DataTable
        columns={columns}
        rows={[]}
        getRowKey={(row) => row.id}
        isLoading
      />,
    );

    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("muestra el estado de error y reintenta", () => {
    const onRetry = vi.fn();
    renderWithIntl(
      <DataTable
        columns={columns}
        rows={[]}
        getRowKey={(row) => row.id}
        error="No se pudieron cargar los datos."
        onRetry={onRetry}
      />,
    );

    expect(screen.getByRole("alert")).toBeInTheDocument();
    screen.getByRole("button", { name: "Reintentar" }).click();
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
