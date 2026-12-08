import { expect, test, appPath } from "./base";

import { AUTH_STATE } from "./auth-state";

test.use({ storageState: AUTH_STATE });

test("crea una plantilla para un tipo de certificado", async ({ page }) => {
  const code = `TPL${Date.now()}`;

  const typeResponse = await page.request.post("./api/v1/certificate-types", {
    data: { code, name: `Tipo ${code}`, active: true },
  });
  const typeBody = await typeResponse.json();
  expect(typeResponse.ok(), JSON.stringify(typeBody)).toBeTruthy();

  await page.goto("./admin/templates/new");
  await page.getByLabel("Nombre").fill(`Plantilla ${code}`);
  await page.getByRole("combobox").click();
  await page.getByRole("option", { name: `Tipo ${code}` }).click();
  await page.getByRole("button", { name: "Crear" }).click();

  await page.waitForURL((url) => url.pathname === appPath("/admin/templates"));

  const listResponse = await page.request.get(
    "./api/v1/templates?page_size=100",
  );
  const listBody = await listResponse.json();
  const created = (listBody.results ?? []).some(
    (template: { name: string }) => template.name === `Plantilla ${code}`,
  );
  expect(created).toBeTruthy();
});

test("la lista de certificados renderiza", async ({ page }) => {
  await page.goto("./admin/certificates");

  await expect(
    page.getByRole("heading", { level: 1, name: "Certificados" }),
  ).toBeVisible();
});

test("la lista de auditoría renderiza", async ({ page }) => {
  await page.goto("./admin/audit");

  await expect(
    page.getByRole("heading", { level: 1, name: "Auditoría" }),
  ).toBeVisible();
});

test("la lista de promociones renderiza", async ({ page }) => {
  await page.goto("./admin/enrollments");

  await expect(
    page.getByRole("heading", { level: 1, name: "Promociones" }),
  ).toBeVisible();
});

test("agrega un participante de forma unitaria", async ({ page }) => {
  const typeRes = await page.request.post("./api/v1/certificate-types", {
    data: { name: `Tipo PAR${Date.now()}`, active: true },
  });
  const type = await typeRes.json();
  await page.request.post(`./api/v1/certificate-types/${type.id}/fields`, {
    data: {
      key: "dni",
      label: "DNI",
      source: "person",
      source_path: "dni",
      data_type: "text",
      required: true,
    },
  });
  await page.request.post(`./api/v1/certificate-types/${type.id}/fields`, {
    data: {
      key: "nombre",
      label: "Nombre",
      source: "person",
      source_path: "full_name",
      data_type: "text",
      required: true,
    },
  });
  const enrollmentRes = await page.request.post("./api/v1/enrollments", {
    data: { certificate_type_id: type.id, name: `Promo ${Date.now()}` },
  });
  const enrollment = await enrollmentRes.json();

  await page.goto(`./admin/enrollments/${enrollment.id}/upload`);
  await page.getByLabel(/^DNI/).fill("12345678");
  await page.getByLabel(/^Nombre/).fill("Ana Pérez");
  await page.getByRole("button", { name: "Agregar participante" }).click();

  await expect(
    page.getByText("Participante agregado correctamente."),
  ).toBeVisible();

  const listResponse = await page.request.get(
    `./api/v1/enrollments/${enrollment.id}/person-enrollments`,
  );
  const listBody = await listResponse.json();
  expect(listBody.count).toBe(1);
});

test("la carga avisa si el tipo no tiene campos", async ({ page }) => {
  const typeRes = await page.request.post("./api/v1/certificate-types", {
    data: { name: `Tipo SIN${Date.now()}`, active: true },
  });
  const type = await typeRes.json();
  const enrollmentRes = await page.request.post("./api/v1/enrollments", {
    data: { certificate_type_id: type.id, name: `Promo S${Date.now()}` },
  });
  const enrollment = await enrollmentRes.json();

  const consoleErrors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") consoleErrors.push(message.text());
  });

  await page.goto(`./admin/enrollments/${enrollment.id}/upload`);
  await expect(
    page.getByText(/no tiene campos definidos/).first(),
  ).toBeVisible();
  expect(consoleErrors.join("\n")).not.toContain("MISSING_MESSAGE");
});

test("define campos base y agrega un asistente por modal", async ({ page }) => {
  const typeRes = await page.request.post("./api/v1/certificate-types", {
    data: { name: `Tipo FLD${Date.now()}`, active: true },
  });
  const type = await typeRes.json();
  const enrollmentRes = await page.request.post("./api/v1/enrollments", {
    data: { certificate_type_id: type.id, name: `Promo F${Date.now()}` },
  });
  const enrollment = await enrollmentRes.json();

  await page.goto(`./admin/certificate-types/${type.id}/edit`);
  await page.getByRole("button", { name: /Agregar campos base/ }).click();
  await expect(page.getByText("dni", { exact: true })).toBeVisible();

  await page.goto(`./admin/enrollments/${enrollment.id}`);
  await page.getByRole("button", { name: "Agregar asistente" }).click();
  await page.getByLabel(/^DNI/).fill("11112222");
  await page.getByLabel(/^Nombre/).fill("María");
  await page.getByRole("button", { name: "Agregar participante" }).click();
  await expect(page.getByRole("dialog")).toBeHidden();

  const listResponse = await page.request.get(
    `./api/v1/enrollments/${enrollment.id}/person-enrollments`,
  );
  expect((await listResponse.json()).count).toBe(1);
});

test("agrega un asistente desde el modal de la promoción", async ({ page }) => {
  const typeRes = await page.request.post("./api/v1/certificate-types", {
    data: { name: `Tipo MOD${Date.now()}`, active: true },
  });
  const type = await typeRes.json();
  await page.request.post(`./api/v1/certificate-types/${type.id}/fields`, {
    data: {
      key: "dni",
      label: "DNI",
      source: "person",
      source_path: "dni",
      data_type: "text",
      required: true,
    },
  });
  await page.request.post(`./api/v1/certificate-types/${type.id}/fields`, {
    data: {
      key: "nombre",
      label: "Nombre",
      source: "person",
      source_path: "full_name",
      data_type: "text",
      required: true,
    },
  });
  const enrollmentRes = await page.request.post("./api/v1/enrollments", {
    data: { certificate_type_id: type.id, name: `Promo ${Date.now()}` },
  });
  const enrollment = await enrollmentRes.json();

  await page.goto(`./admin/enrollments/${enrollment.id}`);
  await page.getByRole("button", { name: "Agregar asistente" }).click();
  await page.getByLabel(/^DNI/).fill("87654321");
  await page.getByLabel(/^Nombre/).fill("Luis Gómez");
  await page.getByRole("button", { name: "Agregar participante" }).click();
  await expect(page.getByRole("dialog")).toBeHidden();

  await expect(page.getByRole("button", { name: "Agregar asistente" })).toBeVisible();

  const listResponse = await page.request.get(
    `./api/v1/enrollments/${enrollment.id}/person-enrollments`,
  );
  const listBody = await listResponse.json();
  expect(listBody.count).toBe(1);
});

test("crea una promoción desde la UI", async ({ page }) => {
  const code = `ENR${Date.now()}`;
  const typeResponse = await page.request.post("./api/v1/certificate-types", {
    data: { code, name: `Tipo ${code}`, active: true },
  });
  expect(typeResponse.ok()).toBeTruthy();

  await page.goto("./admin/enrollments/new");
  await page.getByLabel("Nombre").fill(`Promo ${code}`);
  await page.getByRole("combobox").click();
  await page.getByRole("option", { name: `Tipo ${code}` }).click();
  await page.getByRole("button", { name: "Crear promoción" }).click();

  await page.waitForURL(/\/admin\/enrollments\/[0-9a-fA-F-]+$/);

  const listResponse = await page.request.get(
    "./api/v1/enrollments?page_size=100",
  );
  const listBody = await listResponse.json();
  const created = (listBody.results ?? []).some(
    (enrollment: { name: string }) => enrollment.name === `Promo ${code}`,
  );
  expect(created).toBeTruthy();
});
