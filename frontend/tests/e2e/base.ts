/**
 * Base común de los E2E.
 *
 * - Funcionan en la raíz o bajo un base path (p. ej. `/cert`): las rutas son
 *   relativas a `PLAYWRIGHT_BASE_URL` (T-259).
 * - Toda prueba falla si la página viola la Content-Security-Policy (RNF-35).
 */
import { expect, test as base } from "@playwright/test";

export const BASE_URL = (
  process.env.PLAYWRIGHT_BASE_URL ?? "http://localhost:3000"
).replace(/\/?$/, "/");

export const ADMIN_USER = process.env.E2E_USERNAME ?? "admin";
export const ADMIN_PASSWORD = process.env.E2E_PASSWORD ?? "admin123";

/** Ruta absoluta de la app, con base path. */
export function appPath(path: string): string {
  return `${new URL(BASE_URL).pathname.replace(/\/$/, "")}${path}`;
}

export const test = base.extend<{ cspGuard: void }>({
  cspGuard: [
    async ({ page }, use) => {
      const violations: string[] = [];
      page.on("console", (message) => {
        if (message.text().includes("Content Security Policy")) {
          violations.push(message.text());
        }
      });
      await use();
      expect(violations, "violaciones de CSP").toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };
