import { expect, test } from "@playwright/test";

import { AUTH_STATE } from "./auth-state";

test.use({ storageState: AUTH_STATE });

test("guarda y persiste la configuración SMTP", async ({ page }) => {
  await page.goto("/admin/settings/email");

  await page.getByLabel("Host").fill("smtp.gmail.com");
  await page.getByLabel("Usuario").fill("sender@example.com");
  await page.getByLabel("Contraseña").fill("app-password");
  await page.getByLabel("Correo del remitente").fill("sender@example.com");
  await page.getByRole("button", { name: "Guardar" }).click();

  await expect(page.getByText("Configuración guardada.")).toBeVisible();

  await page.reload();
  await expect(page.getByLabel("Host")).toHaveValue("smtp.gmail.com");
});
