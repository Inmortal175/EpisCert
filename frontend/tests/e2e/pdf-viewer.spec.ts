import { expect, test } from "@playwright/test";

import {
  createCertificateType,
  createTemplate,
  createTemplateVersion,
} from "./admin-helpers";
import { AUTH_STATE } from "./auth-state";

test.use({ storageState: AUTH_STATE });

test("abre el PDF en un modal y cierra con Esc", async ({ page }) => {
  const certificateTypeId = await createCertificateType(page.request);
  const templateId = await createTemplate(page.request, certificateTypeId);
  await createTemplateVersion(page.request, templateId);

  await page.goto(`/admin/templates/${templateId}`);
  await page.getByRole("button", { name: "Ver PDF" }).first().click();

  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await expect(page.getByTestId("pdf-viewer-canvas")).toBeVisible();

  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
});
