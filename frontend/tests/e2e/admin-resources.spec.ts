import { expect, test } from "@playwright/test";

import { AUTH_STATE } from "./auth-state";

test.use({ storageState: AUTH_STATE });

test("crea una plantilla para un tipo de certificado", async ({ page }) => {
  const code = `TPL${Date.now()}`;

  const typeResponse = await page.request.post("/api/v1/certificate-types", {
    data: { code, name: `Tipo ${code}`, active: true },
  });
  const typeBody = await typeResponse.json();
  expect(typeResponse.ok(), JSON.stringify(typeBody)).toBeTruthy();

  await page.goto("/admin/templates/new");
  await page.getByLabel("Nombre").fill(`Plantilla ${code}`);
  await page.getByRole("combobox").click();
  await page.getByRole("option", { name: `Tipo ${code}` }).click();
  await page.getByRole("button", { name: "Crear" }).click();

  await page.waitForURL((url) => url.pathname === "/admin/templates");

  const listResponse = await page.request.get(
    "/api/v1/templates?page_size=100",
  );
  const listBody = await listResponse.json();
  const created = (listBody.results ?? []).some(
    (template: { name: string }) => template.name === `Plantilla ${code}`,
  );
  expect(created).toBeTruthy();
});

test("la lista de certificados renderiza", async ({ page }) => {
  await page.goto("/admin/certificates");

  await expect(
    page.getByRole("heading", { level: 1, name: "Certificados" }),
  ).toBeVisible();
});

test("la lista de auditoría renderiza", async ({ page }) => {
  await page.goto("/admin/audit");

  await expect(
    page.getByRole("heading", { level: 1, name: "Auditoría" }),
  ).toBeVisible();
});

test("la lista de promociones renderiza", async ({ page }) => {
  await page.goto("/admin/enrollments");

  await expect(
    page.getByRole("heading", { level: 1, name: "Promociones" }),
  ).toBeVisible();
});
