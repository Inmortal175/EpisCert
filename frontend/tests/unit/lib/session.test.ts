import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchWithSession, refreshSession } from "@/lib/session";

const ok = () => new Response("{}", { status: 200 });
const unauthorized = () => new Response("{}", { status: 401 });

function urlOf(input: unknown): string {
  return input instanceof Request ? input.url : String(input);
}

// RN-19.11
describe("fetchWithSession", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renews_the_session_and_retries_once_after_401", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(unauthorized())
      .mockResolvedValueOnce(ok()) // refresh
      .mockResolvedValueOnce(ok()); // reintento

    const response = await fetchWithSession(
      "/api/v1/enrollments",
      { method: "POST", body: "{}" },
      fetchMock,
    );

    expect(response.status).toBe(200);
    expect(fetchMock.mock.calls.map(([input]) => urlOf(input))).toEqual([
      "/api/v1/enrollments",
      "/api/v1/auth/refresh",
      "/api/v1/enrollments",
    ]);
  });

  it("keeps_the_request_body_when_retrying_a_Request", async () => {
    const bodies: string[] = [];
    let calls = 0;
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      calls += 1;
      if (input instanceof Request) bodies.push(await input.text());
      return calls === 1 ? unauthorized() : ok();
    });

    await fetchWithSession(
      new Request("http://localhost/api/v1/enrollments", {
        method: "POST",
        body: "datos",
      }),
      undefined,
      fetchMock,
    );

    expect(bodies).toEqual(["datos", "datos"]);
  });

  it("returns_the_401_when_the_session_cannot_be_renewed", async () => {
    const fetchMock = vi.fn(async () => unauthorized());

    const response = await fetchWithSession("/api/v1/auth/me", undefined, fetchMock);

    expect(response.status).toBe(401);
    expect(fetchMock).toHaveBeenCalledTimes(2); // original + refresh
  });

  it.each(["login", "refresh", "logout"])(
    "does_not_renew_after_401_of_auth_%s",
    async (action) => {
      const fetchMock = vi.fn(async () => unauthorized());

      await fetchWithSession(`/api/v1/auth/${action}`, { method: "POST" }, fetchMock);

      expect(fetchMock).toHaveBeenCalledTimes(1);
    },
  );

  it("shares_one_renewal_between_simultaneous_callers", async () => {
    const fetchMock = vi.fn(async () => ok());

    const results = await Promise.all([
      refreshSession(fetchMock),
      refreshSession(fetchMock),
    ]);

    expect(results).toEqual([true, true]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("serializes_renewals_between_tabs_with_web_locks", async () => {
    const request = vi.fn(async (_name: string, task: () => Promise<boolean>) => task());
    vi.stubGlobal("navigator", { locks: { request } });

    await refreshSession(vi.fn(async () => ok()));

    expect(request).toHaveBeenCalledWith("cert-auth-refresh", expect.any(Function));
  });
});
