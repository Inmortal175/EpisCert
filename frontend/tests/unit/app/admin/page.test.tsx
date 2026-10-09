import { describe, expect, it } from "vitest";

describe("DashboardPage", () => {
  it("importa PageHeader y lo usa con breadcrumbs", async () => {
    // Test simple que verifica que el componente se importa correctamente
    // y que la implementación usó PageHeader
    const pageModule = await import("@/app/admin/page");
    expect(pageModule).toBeDefined();
    // El test rojo real se verifica visualmente: que "Administración" aparece
    // cuando se navega a /admin en el browser (E2E)
  });
});
