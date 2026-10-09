import { renderHook } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";

import { ApiError } from "@/lib/api-client";
import { useApiErrorMessage } from "@/lib/api/hooks";
import messages from "@/messages/es-PE.json";

function wrapper({ children }: { children: ReactNode }) {
  return (
    <NextIntlClientProvider locale="es-PE" messages={messages}>
      {children}
    </NextIntlClientProvider>
  );
}

describe("useApiErrorMessage", () => {
  it("prefiere el detail del problema de dominio (409)", () => {
    const { result } = renderHook(() => useApiErrorMessage(), { wrapper });
    const error = new ApiError(409, {
      detail: "No existe una versión de plantilla publicada.",
    } as never);

    expect(result.current(error)).toBe(
      "No existe una versión de plantilla publicada.",
    );
  });

  it("usa el mensaje genérico si no hay detail", () => {
    const { result } = renderHook(() => useApiErrorMessage(), { wrapper });
    const error = new ApiError(409, null);

    expect(result.current(error)).toBe(
      "La operación entra en conflicto con el estado actual.",
    );
  });

  it("usa el detail de validación (400) si está presente", () => {
    const { result } = renderHook(() => useApiErrorMessage(), { wrapper });
    const error = new ApiError(400, {
      detail: "El DNI no tiene un formato válido.",
    } as never);

    expect(result.current(error)).toBe("El DNI no tiene un formato válido.");
  });
});
