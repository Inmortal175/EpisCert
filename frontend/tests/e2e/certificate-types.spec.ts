import { expect, test } from "@playwright/test";

import { AUTH_STATE } from "./auth-state";

test.use({ storageState: AUTH_STATE });

test("crea, edita y desactiva un tipo de certificado", async ({ page }) => {
  const code = `E2E${Date.now()}`;
  const name = `Certificado ${code}`;
  const editedName = `${name} editado`;

  await page.goto("/admin/certificate-types");
  await page.getByRole("link", { name: "Nuevo tipo" }).click();
  await page.waitForURL(
    (url) => url.pathname === "/admin/certificate-types/new",
  );

  await page.getByLabel("Código").fill(code);
  await page.getByLabel("Nombre").fill(name);
  await page.getByRole("button", { name: "Crear" }).click();

  await page.waitForURL((url) => url.pathname === "/admin/certificate-types");
  const row = page.getByRole("row", { name: new RegExp(code) });
  await expect(row).toBeVisible();

  await row.getByRole("link", { name: "Editar" }).click();
  await page.getByLabel("Nombre").fill(editedName);
  await page.getByRole("button", { name: "Guardar" }).click();

  await page.waitForURL((url) => url.pathname === "/admin/certificate-types");
  const editedRow = page.getByRole("row", { name: new RegExp(code) });
  await expect(editedRow).toContainText(editedName);

  await editedRow.getByRole("button", { name: "Desactivar" }).click();
  await page
    .getByRole("alertdialog")
    .getByRole("button", { name: "Desactivar" })
    .click();

  await expect(editedRow.getByText("Inactivo")).toBeVisible();
});

test("valida el formulario de creación", async ({ page }) => {
  await page.goto("/admin/certificate-types/new");

  await page.getByRole("button", { name: "Crear" }).click();

  await expect(
    page.getByText("Este campo es obligatorio.").first(),
  ).toBeVisible();
});

test("filtra los tipos por estado", async ({ page }) => {
  await page.goto("/admin/certificate-types");

  const combo = page.getByRole("combobox");
  await combo.click();
  await page.getByRole("option", { name: "Solo inactivos" }).click();

  await expect(combo).toContainText("Solo inactivos");
});
