import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getPublicThemeSettings } from "@/lib/api/resources/theme";

const payload = {
  primary_color: "#2563eb",
  logo_url: "/cert/api/v1/public/theme-settings/logo",
  updated_at: "2026-01-01T00:00:00-05:00",
};

describe("getPublicThemeSettings", () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    fetchMock = vi.fn(
      async () =>
        new Response(JSON.stringify(payload), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
    );
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it("requests_theme_under_configured_base_path_when_called", async () => {
    await getPublicThemeSettings();
    expect(fetchMock).toHaveBeenCalledWith(
      "/cert/api/v1/public/theme-settings",
      expect.objectContaining({ next: { revalidate: 60 } })
    );
  });
});
