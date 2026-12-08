import { readFileSync } from "node:fs";
import path from "node:path";

import { expect, type APIRequestContext, type Page } from "@playwright/test";

export const PDF_FIXTURE = path.resolve(
  process.cwd(),
  "tests/e2e/fixtures/sample.pdf",
);

export function uniqueCode(prefix: string): string {
  return `${prefix}${Date.now()}${Math.floor(Math.random() * 100000)}`;
}

export async function createCertificateType(
  request: APIRequestContext,
): Promise<string> {
  const code = uniqueCode("E2E");
  const response = await request.post("./api/v1/certificate-types", {
    data: { name: `Tipo ${code}`, active: true },
  });
  const body = await response.json();
  expect(response.ok(), JSON.stringify(body)).toBeTruthy();
  return body.id;
}

export async function createField(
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

export async function createTemplate(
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

export async function createTemplateVersion(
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

export async function canvasBox(page: Page) {
  const canvas = page.locator("canvas").first();
  await expect(canvas).toBeVisible({ timeout: 20_000 });
  const box = await canvas.boundingBox();
  if (!box) {
    throw new Error("sin bounding box del canvas");
  }
  return box;
}

export async function selectDefaultPlacement(page: Page): Promise<void> {
  const box = await canvasBox(page);
  await page.mouse.click(box.x + 0.5 * box.width, box.y + 0.425 * box.height);
}

export async function fetchPlacements(page: Page, versionId: string) {
  const response = await page.request.get(
    `./api/v1/template-versions/${versionId}/placements`,
  );
  return await response.json();
}
