/**
 * Pantalla de emisión de punta a punta (RF-09, RN-09.12..RN-09.17).
 * Para ejercitar la rama asíncrona, el stack debe tener
 * `ISSUANCE_ASYNC_THRESHOLD` menor que PARTICIPANTS.
 */
import type { APIResponse } from "@playwright/test";

import {
  createCertificateType,
  createTemplate,
  createTemplateVersion,
} from "./admin-helpers";
import { AUTH_STATE } from "./auth-state";
import { expect, test } from "./base";

test.use({ storageState: AUTH_STATE });

const PARTICIPANTS = 5;

async function ok(response: APIResponse) {
  const body = await response.json();
  expect(response.ok(), JSON.stringify(body)).toBeTruthy();
  return body;
}

test("emite una promoción y muestra que se completó", async ({ page }) => {
  test.setTimeout(90_000);
  const request = page.request;
  const typeId = await createCertificateType(request);
  const fields: Record<string, string> = {};
  for (const [key, sourcePath] of [
    ["dni", "dni"],
    ["nombre", "full_name"],
  ]) {
    const field = await ok(
      await request.post(`./api/v1/certificate-types/${typeId}/fields`, {
        data: {
          key,
          label: key,
          source: "person",
          source_path: sourcePath,
          data_type: "text",
          required: true,
        },
      }),
    );
    fields[key] = field.id;
  }

  const templateId = await createTemplate(request, typeId);
  const versionId = await createTemplateVersion(request, templateId);
  const placements = `./api/v1/template-versions/${versionId}/placements`;
  const qr = await ok(await request.post("./api/v1/assets/qr"));
  await ok(
    await request.post(placements, {
      data: {
        kind: "field",
        field_definition_id: fields.nombre,
        page: 1,
        x_ratio: "0.1",
        y_ratio: "0.2",
        w_ratio: "0.6",
        h_ratio: "0.05",
      },
    }),
  );
  await ok(
    await request.post(placements, {
      data: {
        kind: "image",
        asset_id: qr.id,
        page: 1,
        x_ratio: "0.7",
        y_ratio: "0.7",
        w_ratio: "0.2",
        h_ratio: "0.14",
      },
    }),
  );
  await ok(await request.post(`./api/v1/template-versions/${versionId}/publish`));
  await ok(await request.post(`./api/v1/template-versions/${versionId}/activate`));

  const enrollment = await ok(
    await request.post("./api/v1/enrollments", {
      data: { certificate_type_id: typeId, name: `Emisión ${Date.now()}` },
    }),
  );
  const seed = Date.now() % 10_000;
  for (let index = 0; index < PARTICIPANTS; index += 1) {
    const dni = String(seed * 1000 + index).padStart(8, "9");
    await ok(
      await request.post(`./api/v1/enrollments/${enrollment.id}/participants`, {
        data: { values: { dni, nombre: `Persona ${index}` } },
      }),
    );
  }

  await page.goto(`./admin/enrollments/${enrollment.id}/issue`);
  await page.getByRole("button", { name: "Marcar como lista" }).click();
  await page
    .getByRole("alertdialog")
    .getByRole("button", { name: "Marcar como lista" })
    .click();
  await page.getByRole("button", { name: "Emitir certificados" }).click();
  const issued = page.waitForResponse((response) =>
    response.url().endsWith(`/enrollments/${enrollment.id}/issue`),
  );
  await page
    .getByRole("alertdialog")
    .getByRole("button", { name: "Emitir certificados" })
    .click();

  expect((await issued).status()).toBe(202);
  await expect(page.getByText("Emisión completada.")).toBeVisible({
    timeout: 60_000,
  });
});
