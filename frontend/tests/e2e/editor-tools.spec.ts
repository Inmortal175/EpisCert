import { expect, test, type Page } from "@playwright/test";

import {
  canvasBox,
  createCertificateType,
  createField,
  createTemplate,
  createTemplateVersion,
  fetchPlacements,
  selectDefaultPlacement,
} from "./admin-helpers";
import { AUTH_STATE } from "./auth-state";

test.use({ storageState: AUTH_STATE });

async function openEditor(page: Page): Promise<string> {
  const certificateTypeId = await createCertificateType(page.request);
  await createField(page.request, certificateTypeId);
  const templateId = await createTemplate(page.request, certificateTypeId);
  const versionId = await createTemplateVersion(page.request, templateId);

  await page.goto(`/admin/templates/${templateId}/versions/${versionId}`);
  await canvasBox(page);
  await page.getByRole("button", { name: "Agregar" }).first().click();
  return versionId;
}

async function saveAndWait(page: Page): Promise<void> {
  const save = page.getByRole("button", { name: "Guardar" });
  await save.click();
  await expect(save).toBeDisabled();
}

test("undo revierte el duplicado antes de guardar", async ({ page }) => {
  const versionId = await openEditor(page);

  await selectDefaultPlacement(page);
  await page.keyboard.press("Control+d");
  await page.keyboard.press("Control+z");
  await saveAndWait(page);

  const placements = await fetchPlacements(page, versionId);
  expect(placements.field_placements).toHaveLength(1);
});
