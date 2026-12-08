import { readFileSync } from "node:fs";
import path from "node:path";

import type { APIRequestContext } from "@playwright/test";

import { expect, test } from "./base";

import { AUTH_STATE } from "./auth-state";

// Ventana alta: el campo por defecto queda a ~720 px y debe ser visible para arrastrarlo.
test.use({ storageState: AUTH_STATE, viewport: { width: 1280, height: 1100 } });

const PDF_FIXTURE = path.resolve(
  process.cwd(),
  "tests/e2e/fixtures/sample.pdf",
);

function uniqueCode(prefix: string): string {
  return `${prefix}${Date.now()}${Math.floor(Math.random() * 100000)}`;
}

async function createCertificateType(
  request: APIRequestContext,
): Promise<string> {
  const code = uniqueCode("EDT");
  const response = await request.post("./api/v1/certificate-types", {
    data: { code, name: `Tipo ${code}`, active: true },
  });
  const body = await response.json();
  expect(response.ok(), JSON.stringify(body)).toBeTruthy();
  expect(body.id, JSON.stringify(body)).toBeTruthy();
  return body.id;
}

async function createTemplate(
  request: APIRequestContext,
  certificateTypeId: string,
): Promise<string> {
  const response = await request.post("./api/v1/templates", {
    data: {
      certificate_type_id: certificateTypeId,
      name: `Plantilla ${uniqueCode("P")}`,
      active: true,
    },
  });
  const body = await response.json();
  expect(response.ok(), JSON.stringify(body)).toBeTruthy();
  return body.id;
}

async function createVersion(
  request: APIRequestContext,
  templateId: string,
): Promise<string> {
  const response = await request.post(
    `./api/v1/templates/${templateId}/versions`,
    {
      multipart: {
        pdf: {
          name: "sample.pdf",
          mimeType: "application/pdf",
          buffer: readFileSync(PDF_FIXTURE),
        },
        pdf_presigned: "false",
      },
    },
  );
  const body = await response.json();
  expect(response.ok(), JSON.stringify(body)).toBeTruthy();
  return body.id;
}

async function createField(
  request: APIRequestContext,
  certificateTypeId: string,
  key = "nombre",
): Promise<void> {
  const response = await request.post(
    `./api/v1/certificate-types/${certificateTypeId}/fields`,
    {
      data: {
        key,
        label: key,
        source: "person",
        source_path: "full_name",
        data_type: "text",
        required: true,
      },
    },
  );
  const body = await response.json();
  expect(response.ok(), JSON.stringify(body)).toBeTruthy();
}

async function setupEditor(page: import("@playwright/test").Page) {
  const certificateTypeId = await createCertificateType(page.request);
  await createField(page.request, certificateTypeId);
  const templateId = await createTemplate(page.request, certificateTypeId);
  const versionId = await createVersion(page.request, templateId);
  await page.goto(`./admin/templates/${templateId}/versions/${versionId}`);
  await expect(page.locator("canvas").first()).toBeVisible({
    timeout: 20_000,
  });
  return { templateId, versionId };
}

async function canvasBox(page: import("@playwright/test").Page) {
  const canvas = page.locator("canvas").first();
  await expect(canvas).toBeVisible({ timeout: 20_000 });
  const box = await canvas.boundingBox();
  if (!box) {
    throw new Error("sin bounding box del canvas");
  }
  return box;
}

async function selectDefaultPlacement(page: import("@playwright/test").Page) {
  const box = await canvasBox(page);
  await page.mouse.click(
    box.x + 0.5 * box.width,
    box.y + 0.425 * box.height,
  );
}

async function fetchPlacements(
  page: import("@playwright/test").Page,
  versionId: string,
) {
  const response = await page.request.get(
    `./api/v1/template-versions/${versionId}/placements`,
  );
  return await response.json();
}

test("sube una versión y abre el editor", async ({ page }) => {
  const certificateTypeId = await createCertificateType(page.request);
  const templateId = await createTemplate(page.request, certificateTypeId);

  await page.goto(`./admin/templates/${templateId}`);
  await page.getByRole("button", { name: "Nueva versión" }).click();
  await page.setInputFiles('input[type="file"]', PDF_FIXTURE);
  await expect(page.getByText(/sample\.pdf/)).toBeVisible();
  await page.getByRole("button", { name: "Crear versión" }).click();

  await page.waitForURL((url) => /\/versions\/[0-9a-f-]+$/.test(url.pathname));
  await expect(
    page.getByRole("heading", { level: 1, name: "Editor de plantilla" }),
  ).toBeVisible();
});

test("renderiza el PDF en el editor", async ({ page }) => {
  const certificateTypeId = await createCertificateType(page.request);
  const templateId = await createTemplate(page.request, certificateTypeId);
  const versionId = await createVersion(page.request, templateId);

  await page.goto(`./admin/templates/${templateId}/versions/${versionId}`);

  await expect(page.locator("canvas").first()).toBeVisible({
    timeout: 20_000,
  });
});

test("agrega un campo, guarda y persiste al recargar", async ({ page }) => {
  await setupEditor(page);

  await page.getByRole("button", { name: "Agregar" }).first().click();
  await page.getByRole("button", { name: "Guardar" }).click();
  await expect(
    page.getByText("Todos los campos ya están colocados."),
  ).toBeVisible();

  await page.reload();
  await expect(page.locator("canvas").first()).toBeVisible({
    timeout: 20_000,
  });
  await expect(
    page.getByText("Todos los campos ya están colocados."),
  ).toBeVisible();
});

test("abre el diálogo de vista previa", async ({ page }) => {
  await setupEditor(page);

  await page.getByRole("button", { name: "Vista previa" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("nombre")).toBeVisible();
  await expect(
    dialog.getByRole("button", { name: "Generar vista previa" }),
  ).toBeVisible();
});

test("publica y deja la versión en solo lectura", async ({ page }) => {
  await setupEditor(page);

  await page.getByRole("button", { name: "Agregar" }).first().click();
  await page.getByRole("button", { name: "Guardar" }).click();
  await expect(
    page.getByText("Todos los campos ya están colocados."),
  ).toBeVisible();

  await page.getByRole("button", { name: "Publicar" }).click();
  await page
    .getByRole("alertdialog")
    .getByRole("button", { name: "Publicar" })
    .click();

  await expect(
    page.getByText("Versión publicada (solo lectura)."),
  ).toBeVisible();
});

test("mueve un placement y persiste la posición", async ({ page }) => {
  const { versionId } = await setupEditor(page);
  await page.getByRole("button", { name: "Agregar" }).first().click();

  const box = await canvasBox(page);
  await page.mouse.move(box.x + 0.5 * box.width, box.y + 0.425 * box.height);
  await page.mouse.down();
  await page.mouse.move(
    box.x + 0.5 * box.width + 30,
    box.y + 0.425 * box.height + 40,
    { steps: 8 },
  );
  await page.mouse.up();

  const save = page.getByRole("button", { name: "Guardar" });
  await save.click();
  await expect(save).toBeDisabled();

  const placements = await fetchPlacements(page, versionId);
  expect(Number(placements.field_placements[0].x_ratio)).toBeGreaterThan(0.12);
});

test("elimina un placement seleccionado", async ({ page }) => {
  const { versionId } = await setupEditor(page);
  await page.getByRole("button", { name: "Agregar" }).first().click();
  await selectDefaultPlacement(page);

  await page.getByRole("button", { name: "Eliminar placement" }).click();
  const save = page.getByRole("button", { name: "Guardar" });
  await save.click();
  await expect(save).toBeDisabled();

  const placements = await fetchPlacements(page, versionId);
  expect(placements.field_placements).toHaveLength(0);
});

test("edita el formato y persiste el tamaño", async ({ page }) => {
  const { versionId } = await setupEditor(page);
  await page.getByRole("button", { name: "Agregar" }).first().click();
  await selectDefaultPlacement(page);

  await page.getByLabel("Tamaño (pt)").fill("30");
  const save = page.getByRole("button", { name: "Guardar" });
  await save.click();
  await expect(save).toBeDisabled();

  const placements = await fetchPlacements(page, versionId);
  expect(
    Number(placements.field_placements[0].paragraph_format.font_size_pt),
  ).toBe(30);
});
