import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "@/lib/api-client";
import { useApiQuery } from "@/lib/api/hooks/use-api-query";
import { renderWithIntl } from "@/tests/unit/test-utils";

function Consumer({ fetcher }: { fetcher: () => Promise<string> }) {
  const { data, error, isLoading, refetch } = useApiQuery("test-key", fetcher);

  return (
    <div>
      <span data-testid="loading">{String(isLoading)}</span>
      <span data-testid="data">{data ?? "none"}</span>
      <span data-testid="error">{error ?? "none"}</span>
      <button onClick={refetch}>refetch</button>
    </div>
  );
}

describe("useApiQuery", () => {
  it("expone los datos resueltos", async () => {
    const fetcher = vi.fn().mockResolvedValue("hola");

    renderWithIntl(<Consumer fetcher={fetcher} />);

    await waitFor(() =>
      expect(screen.getByTestId("data")).toHaveTextContent("hola"),
    );
    expect(screen.getByTestId("loading")).toHaveTextContent("false");
  });

  it("traduce el error de la API", async () => {
    const fetcher = vi
      .fn()
      .mockRejectedValue(
        new ApiError(404, { type: "about:blank", title: "No encontrado", status: 404 }),
      );

    renderWithIntl(<Consumer fetcher={fetcher} />);

    await waitFor(() =>
      expect(screen.getByTestId("error")).toHaveTextContent(
        "El recurso no existe.",
      ),
    );
  });

  it("refetch vuelve a ejecutar el fetcher", async () => {
    const fetcher = vi.fn().mockResolvedValue("hola");

    renderWithIntl(<Consumer fetcher={fetcher} />);
    await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));

    await userEvent.click(screen.getByRole("button", { name: "refetch" }));

    await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  });
});
