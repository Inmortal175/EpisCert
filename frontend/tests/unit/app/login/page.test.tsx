import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

const { replaceMock } = vi.hoisted(() => ({ replaceMock: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    replace: replaceMock,
    push: replaceMock,
    refresh: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    prefetch: vi.fn(),
  }),
  usePathname: () => "/login",
}));

vi.mock("@/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api-client")>();
  return {
    ...actual,
    apiClient: { GET: vi.fn(), POST: vi.fn() },
    setUnauthorizedHandler: vi.fn(),
  };
});

import LoginPage from "@/app/login/page";
import { apiClient, ApiError } from "@/lib/api-client";
import { AuthProvider } from "@/lib/auth";
import messages from "@/messages/es-PE.json";

const getMock = apiClient.GET as unknown as Mock;
const postMock = apiClient.POST as unknown as Mock;

const ADMIN = { id: 1, username: "admin", email: "admin@example.com" };

function renderLogin() {
  return render(
    <NextIntlClientProvider locale="es-PE" messages={messages}>
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    </NextIntlClientProvider>,
  );
}

async function fillCredentials(username: string, password: string) {
  await userEvent.type(screen.getByLabelText("Usuario"), username);
  await userEvent.type(screen.getByLabelText("Contraseña"), password);
}

beforeEach(() => {
  vi.clearAllMocks();
  getMock.mockResolvedValue({ data: undefined });
});

describe("LoginPage", () => {
  it("muestra validación zod al enviar el formulario vacío", async () => {
    renderLogin();

    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));

    expect(
      await screen.findAllByText("Este campo es obligatorio."),
    ).toHaveLength(2);
    expect(postMock).not.toHaveBeenCalled();
  });

  it("login exitoso llama a /auth/login y redirige a /admin", async () => {
    postMock.mockResolvedValue({ data: { access: "a", refresh: "r" } });
    getMock.mockResolvedValue({ data: ADMIN });

    renderLogin();
    await fillCredentials("admin", "admin123");
    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));

    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/admin"));
    expect(postMock).toHaveBeenCalledWith("/auth/login", {
      body: { username: "admin", password: "admin123" },
    });
  });

  it("un 429 muestra el tiempo de reintento", async () => {
    postMock.mockRejectedValue(
      new ApiError(
        429,
        { type: "about:blank", title: "Too Many Requests", status: 429 },
        30,
      ),
    );

    renderLogin();
    await fillCredentials("admin", "admin123");
    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));

    expect(await screen.findByText(/30 segundos/)).toBeInTheDocument();
    expect(replaceMock).not.toHaveBeenCalled();
  });

  it("un 401 muestra credenciales inválidas", async () => {
    postMock.mockRejectedValue(
      new ApiError(401, {
        type: "about:blank",
        title: "No autenticado",
        status: 401,
        code: "not_authenticated",
      }),
    );

    renderLogin();
    await fillCredentials("admin", "incorrecta");
    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));

    expect(
      await screen.findByText("Usuario o contraseña incorrectos."),
    ).toBeInTheDocument();
  });
});
