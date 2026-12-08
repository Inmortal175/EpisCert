import { expect, test, appPath } from "./base";

test("la home pública busca por DNI y muestra el acceso admin", async ({
  page,
}) => {
  await page.goto("./");

  await expect(page.getByLabel("DNI")).toBeVisible();
  await page.getByLabel("DNI").fill("00000000");
  await page.getByRole("button", { name: "Buscar" }).click();

  await expect(
    page.getByText("No se encontraron certificados para ese DNI."),
  ).toBeVisible();

  await expect(
    page.getByRole("link", { name: "Acceso administrativo" }),
  ).toHaveAttribute("href", appPath("/admin"));
});
