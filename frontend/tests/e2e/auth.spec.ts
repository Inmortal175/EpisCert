import { expect, test, appPath, ADMIN_USER, ADMIN_PASSWORD } from "./base";

test("usuario sin sesión es redirigido de /admin a /login", async ({
  page,
}) => {
  await page.goto("./admin");

  await page.waitForURL((url) => url.pathname === appPath("/login"));
  await expect(
    page.getByRole("heading", { level: 1, name: "Iniciar sesión" }),
  ).toBeVisible();
});

test("la página de login muestra los campos del formulario", async ({
  page,
}) => {
  await page.goto("./login");

  await expect(page.getByLabel("Usuario")).toBeVisible();
  await expect(page.getByLabel("Contraseña", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Ingresar" })).toBeVisible();
});

test("el formulario vacío muestra validación del lado del cliente", async ({
  page,
}) => {
  await page.goto("./login");

  await page.getByRole("button", { name: "Ingresar" }).click();

  await expect(page.getByText("Este campo es obligatorio.")).toHaveCount(2);
});

test("credenciales inválidas muestran un error", async ({ page }) => {
  await page.goto("./login");

  await page.getByLabel("Usuario").fill(`sin-acceso-${Date.now()}`);
  await page.getByLabel("Contraseña", { exact: true }).fill("clave-incorrecta");
  await page.getByRole("button", { name: "Ingresar" }).click();

  await expect(
    page.getByText("Usuario o contraseña incorrectos."),
  ).toBeVisible();
});

test("login válido entra a /admin y logout cierra la sesión", async ({
  page,
  context,
}) => {
  await page.goto("./login");

  await page.getByLabel("Usuario").fill(ADMIN_USER);
  await page.getByLabel("Contraseña", { exact: true }).fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();

  await page.waitForURL((url) => url.pathname === appPath("/admin"));
  await expect(
    page.getByRole("heading", { level: 1, name: "Panel de control" }),
  ).toBeVisible();

  const cookiesAfterLogin = await context.cookies();
  expect(
    cookiesAfterLogin.some((cookie) => cookie.name === "access_token"),
  ).toBe(true);

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await page.waitForURL((url) => url.pathname === appPath("/login"));

  const cookiesAfterLogout = await context.cookies();
  expect(
    cookiesAfterLogout.some((cookie) => cookie.name === "access_token"),
  ).toBe(false);
});
