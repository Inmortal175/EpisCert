/** Pantallas que usan iframe, imágenes o estilos dinámicos, bajo la CSP (RNF-35). */
import { AUTH_STATE } from "./auth-state";
import { expect, test } from "./base";

test.use({ storageState: AUTH_STATE });

test("la vista previa del correo se muestra sin violar la CSP", async ({
  page,
}) => {
  await page.goto("./admin/settings/institution");

  const preview = page.frameLocator("iframe");
  await expect(preview.locator("body")).not.toBeEmpty();
  await page.waitForLoadState("networkidle");
});

for (const path of ["./admin", "./admin/settings/branding", "./"]) {
  test(`carga ${path} sin violar la CSP`, async ({ page }) => {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await expect(page.locator("body")).not.toBeEmpty();
  });
}
