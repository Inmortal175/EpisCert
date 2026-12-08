import { mkdirSync } from "node:fs";
import path from "node:path";

import { request } from "@playwright/test";

import { AUTH_STATE } from "./auth-state";
import { ADMIN_PASSWORD, ADMIN_USER, BASE_URL } from "./base";

export default async function globalSetup(): Promise<void> {
  const context = await request.newContext({
    baseURL: BASE_URL,
    ignoreHTTPSErrors: true,
  });
  const response = await context.post("./api/v1/auth/login", {
    data: { username: ADMIN_USER, password: ADMIN_PASSWORD },
  });

  if (!response.ok()) {
    throw new Error(
      `No se pudo autenticar para E2E (HTTP ${response.status()}). ` +
        "¿Se sembró el admin (make fe-e2e)?",
    );
  }

  mkdirSync(path.dirname(AUTH_STATE), { recursive: true });
  await context.storageState({ path: AUTH_STATE });
  await context.dispose();
}
