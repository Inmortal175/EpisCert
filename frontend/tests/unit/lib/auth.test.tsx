import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api-client", () => ({
  apiClient: { GET: vi.fn(), POST: vi.fn() },
  setUnauthorizedHandler: vi.fn(),
}));

import { apiClient } from "@/lib/api-client";
import { AuthProvider, useAuth } from "@/lib/auth";

const getMock = apiClient.GET as unknown as Mock;
const postMock = apiClient.POST as unknown as Mock;

const ADMIN = { id: 1, username: "admin", email: "admin@example.com" };

function Consumer() {
  const { user, isLoading, logout } = useAuth();

  if (isLoading) {
    return <p>resolviendo</p>;
  }

  return (
    <div>
      <span data-testid="username">{user?.username ?? "anon"}</span>
      <button
        onClick={() => {
          void logout();
        }}
      >
        logout
      </button>
    </div>
  );
}

function renderWithProvider() {
  return render(
    <AuthProvider>
      <Consumer />
    </AuthProvider>,
  );
}

describe("AuthProvider", () => {
  it("resuelve la sesión desde /auth/me al montar", async () => {
    getMock.mockResolvedValue({ data: ADMIN });

    renderWithProvider();

    expect(await screen.findByTestId("username")).toHaveTextContent("admin");
    expect(getMock).toHaveBeenCalledWith("/auth/me");
  });

  it("logout llama a /auth/logout y limpia el usuario", async () => {
    getMock.mockResolvedValue({ data: ADMIN });
    postMock.mockResolvedValue({ data: undefined });

    renderWithProvider();
    await screen.findByText("admin");

    await userEvent.click(screen.getByRole("button", { name: "logout" }));

    await waitFor(() =>
      expect(screen.getByTestId("username")).toHaveTextContent("anon"),
    );
    expect(postMock).toHaveBeenCalledWith("/auth/logout");
  });
});
