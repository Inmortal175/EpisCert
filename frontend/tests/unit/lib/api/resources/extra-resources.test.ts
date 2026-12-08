import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api-client", () => ({
  apiClient: {
    GET: vi.fn(),
    POST: vi.fn(),
    PATCH: vi.fn(),
    PUT: vi.fn(),
    DELETE: vi.fn(),
  },
}));

import { apiClient } from "@/lib/api-client";
import {
  assetContentUrl,
  listAssets,
  uploadAsset,
} from "@/lib/api/resources/assets";
import { listAuditLogs } from "@/lib/api/resources/audit-logs";
import {
  certificateDownloadUrl,
  fetchCertificatePdf,
  listCertificates,
  retrieveCertificate,
  revokeCertificate,
} from "@/lib/api/resources/certificates";
import {
  getEmailSettings,
  listEmailLogs,
  sendEnrollmentEmails,
  testEmailSettings,
  updateEmailSettings,
} from "@/lib/api/resources/email";
import {
  addEnrollmentParticipant,
  createEnrollment,
  enrollmentErrorsCsvUrl,
  enrollmentTemplateUrl,
  issueEnrollment,
  listEnrollments,
  listPersonEnrollments,
  markEnrollmentReady,
  retrieveEnrollment,
  uploadEnrollmentExcel,
} from "@/lib/api/resources/enrollments";
import {
  createTemplate,
  getTemplate,
  listTemplates,
} from "@/lib/api/resources/templates";

const getMock = apiClient.GET as unknown as Mock;
const postMock = apiClient.POST as unknown as Mock;
const patchMock = apiClient.PATCH as unknown as Mock;
const putMock = apiClient.PUT as unknown as Mock;

beforeEach(() => {
  vi.clearAllMocks();
  getMock.mockResolvedValue({ data: undefined });
  postMock.mockResolvedValue({ data: undefined });
  patchMock.mockResolvedValue({ data: undefined });
  putMock.mockResolvedValue({ data: undefined });
});

describe("certificates resource", () => {
  it("listCertificates mapea filtros", async () => {
    getMock.mockResolvedValue({ data: { results: [] } });
    await listCertificates({ page: 2, status: "revoked", pageSize: 5 });
    expect(getMock).toHaveBeenCalledWith("/certificates", {
      params: {
        query: {
          page: 2,
          page_size: 5,
          certificate_type_id: undefined,
          status: "revoked",
          person_enrollment_id: undefined,
        },
      },
    });
  });

  it("retrieveCertificate consulta por id", async () => {
    getMock.mockResolvedValue({ data: { id: "c1" } });
    await retrieveCertificate("c1");
    expect(getMock).toHaveBeenCalledWith("/certificates/{id}", {
      params: { path: { id: "c1" } },
    });
  });

  it("revokeCertificate publica el motivo", async () => {
    await revokeCertificate("c1", "motivo válido");
    expect(postMock).toHaveBeenCalledWith("/certificates/{id}/revoke", {
      params: { path: { id: "c1" } },
      body: { reason: "motivo válido" },
    });
  });

  it("certificateDownloadUrl arma la URL de descarga", () => {
    expect(certificateDownloadUrl("c1")).toContain("/certificates/c1/download");
  });

  it("fetchCertificatePdf pide arrayBuffer", async () => {
    getMock.mockResolvedValue({ data: new ArrayBuffer(0) });
    await fetchCertificatePdf("c1");
    expect(getMock).toHaveBeenCalledWith("/certificates/{id}/download", {
      params: { path: { id: "c1" } },
      parseAs: "arrayBuffer",
    });
  });
});

describe("audit-logs resource", () => {
  it("listAuditLogs mapea filtros", async () => {
    getMock.mockResolvedValue({ data: { results: [] } });
    await listAuditLogs({ action: "excel_ingested", entityType: "batch" });
    expect(getMock).toHaveBeenCalledWith("/audit-logs", {
      params: {
        query: {
          page: undefined,
          page_size: undefined,
          action: "excel_ingested",
          entity_type: "batch",
          from: undefined,
          to: undefined,
        },
      },
    });
  });
});

describe("templates resource", () => {
  it("listTemplates mapea filtros", async () => {
    getMock.mockResolvedValue({ data: { results: [] } });
    await listTemplates({ certificateTypeId: "ct1" });
    expect(getMock).toHaveBeenCalledWith("/templates", {
      params: {
        query: {
          page: undefined,
          page_size: undefined,
          certificate_type_id: "ct1",
        },
      },
    });
  });

  it("createTemplate hace POST", async () => {
    postMock.mockResolvedValue({ data: { id: "t1" } });
    await createTemplate({ certificate_type_id: "ct1", name: "T", active: true });
    expect(postMock).toHaveBeenCalledWith("/templates", {
      body: { certificate_type_id: "ct1", name: "T", active: true },
    });
  });

  it("getTemplate consulta por id", async () => {
    getMock.mockResolvedValue({ data: { id: "t1" } });
    await getTemplate("t1");
    expect(getMock).toHaveBeenCalledWith("/templates/{id}", {
      params: { path: { id: "t1" } },
    });
  });
});

describe("email resource", () => {
  it("getEmailSettings hace GET", async () => {
    getMock.mockResolvedValue({ data: { configured: false } });
    await getEmailSettings();
    expect(getMock).toHaveBeenCalledWith("/email-settings");
  });

  it("updateEmailSettings hace PUT", async () => {
    putMock.mockResolvedValue({ data: {} });
    await updateEmailSettings({ host: "smtp.example.com" });
    expect(putMock).toHaveBeenCalledWith("/email-settings", {
      body: { host: "smtp.example.com" },
    });
  });

  it("testEmailSettings publica el destinatario", async () => {
    postMock.mockResolvedValue({ data: { sent: true } });
    await testEmailSettings("a@example.com");
    expect(postMock).toHaveBeenCalledWith("/email-settings/test", {
      body: { to: "a@example.com" },
    });
  });

  it("sendEnrollmentEmails publica force", async () => {
    postMock.mockResolvedValue({ data: { sent: 0 } });
    await sendEnrollmentEmails("e1", true);
    expect(postMock).toHaveBeenCalledWith("/enrollments/{id}/send-emails", {
      params: { path: { id: "e1" } },
      body: { force: true },
    });
  });

  it("listEmailLogs mapea filtros", async () => {
    getMock.mockResolvedValue({ data: { results: [] } });
    await listEmailLogs({ status: "error", enrollmentId: "e1" });
    expect(getMock).toHaveBeenCalledWith("/email-logs", {
      params: {
        query: {
          page: undefined,
          page_size: undefined,
          enrollment_id: "e1",
          status: "error",
        },
      },
    });
  });
});

describe("enrollments resource", () => {
  it("listEnrollments mapea filtros", async () => {
    getMock.mockResolvedValue({ data: { results: [] } });
    await listEnrollments({ page: 1, status: "ready" });
    expect(getMock).toHaveBeenCalledWith("/enrollments", {
      params: {
        query: {
          page: 1,
          page_size: undefined,
          certificate_type_id: undefined,
          status: "ready",
        },
      },
    });
  });

  it("retrieveEnrollment consulta por id", async () => {
    getMock.mockResolvedValue({ data: { id: "e1" } });
    await retrieveEnrollment("e1");
    expect(getMock).toHaveBeenCalledWith("/enrollments/{id}", {
      params: { path: { id: "e1" } },
    });
  });

  it("createEnrollment hace POST", async () => {
    postMock.mockResolvedValue({ data: { id: "e1" } });
    await createEnrollment({
      certificate_type_id: "ct1",
      name: "Promo",
    });
    expect(postMock).toHaveBeenCalledWith("/enrollments", {
      body: { certificate_type_id: "ct1", name: "Promo" },
    });
  });

  it("listPersonEnrollments mapea status", async () => {
    getMock.mockResolvedValue({ data: { results: [] } });
    await listPersonEnrollments("e1", { page: 3, status: "error" });
    expect(getMock).toHaveBeenCalledWith(
      "/enrollments/{id}/person-enrollments",
      {
        params: {
          path: { id: "e1" },
          query: { page: 3, page_size: undefined, status: "error" },
        },
      },
    );
  });

  it("uploadEnrollmentExcel publica multipart con mapping", async () => {
    postMock.mockResolvedValue({ data: { ok_rows: 1 } });
    await uploadEnrollmentExcel(
      "e1",
      new File(["x"], "data.xlsx"),
      { A: "dni" },
    );
    const [path, init] = postMock.mock.calls[0] as [
      string,
      { params: unknown; body: FormData },
    ];
    expect(path).toBe("/enrollments/{id}/upload");
    expect(init.params).toEqual({ path: { id: "e1" } });
    expect(init.body.get("mapping")).toBe(JSON.stringify({ A: "dni" }));
  });

  it("enrollmentErrorsCsvUrl arma la URL", () => {
    expect(enrollmentErrorsCsvUrl("e1", "b1")).toBe(
      "/api/v1/enrollments/e1/batches/b1/errors.csv",
    );
  });

  it("enrollmentTemplateUrl arma la URL", () => {
    expect(enrollmentTemplateUrl("e1")).toBe(
      "/api/v1/enrollments/e1/template.xlsx",
    );
  });

  it("addEnrollmentParticipant publica los valores", async () => {
    postMock.mockResolvedValue({ data: { id: "pe1" } });
    await addEnrollmentParticipant("e1", { dni: "12345678" });
    expect(postMock).toHaveBeenCalledWith("/enrollments/{id}/participants", {
      params: { path: { id: "e1" } },
      body: { values: { dni: "12345678" } },
    });
  });

  it("markEnrollmentReady hace POST", async () => {
    postMock.mockResolvedValue({ data: { status: "ready" } });
    await markEnrollmentReady("e1");
    expect(postMock).toHaveBeenCalledWith("/enrollments/{id}/mark-ready", {
      params: { path: { id: "e1" } },
    });
  });

  it("issueEnrollment hace POST", async () => {
    postMock.mockResolvedValue({ data: { issued: 1 } });
    await issueEnrollment("e1");
    expect(postMock).toHaveBeenCalledWith("/enrollments/{id}/issue", {
      params: { path: { id: "e1" } },
    });
  });
});

describe("assets resource", () => {
  it("listAssets mapea kind", async () => {
    getMock.mockResolvedValue({ data: [] });
    await listAssets("seal");
    expect(getMock).toHaveBeenCalledWith("/assets", {
      params: { query: { kind: "seal" } },
    });
  });

  it("assetContentUrl arma la URL", () => {
    expect(assetContentUrl("a1")).toBe("/api/v1/assets/a1/content");
  });

  it("uploadAsset publica multipart", async () => {
    postMock.mockResolvedValue({ data: { id: "a1" } });
    await uploadAsset("logo", new File(["x"], "logo.png"));
    const [path, init] = postMock.mock.calls[0] as [
      string,
      { body: FormData },
    ];
    expect(path).toBe("/assets");
    expect(init.body.get("kind")).toBe("logo");
  });
});

// T-240: las URLs que el navegador usa directamente (img src, descargas) deben
// llevar el base path; si no, bajo `/cert` apuntan a la raíz y dan 404.
describe("URLs directas bajo base path", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("assetContentUrl incluye el base path", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    expect(assetContentUrl("a1")).toBe("/cert/api/v1/assets/a1/content");
  });

  it("enrollmentErrorsCsvUrl incluye el base path", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    expect(enrollmentErrorsCsvUrl("e1", "b1")).toBe(
      "/cert/api/v1/enrollments/e1/batches/b1/errors.csv",
    );
  });

  it("enrollmentTemplateUrl incluye el base path", () => {
    vi.stubEnv("NEXT_PUBLIC_API_URL", "/cert/api/v1");
    expect(enrollmentTemplateUrl("e1")).toBe("/cert/api/v1/enrollments/e1/template.xlsx");
  });
});
