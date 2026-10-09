/** Tipos y filtros puros de la búsqueda pública de certificados (RF-11). */

export interface CertificateSummary {
  certificate_type_name: string;
  certificate_code: string;
  issued_at: string;
  status: "issued" | "revoked";
  token: string;
}

export type StatusFilter = "all" | "issued" | "revoked";

export interface CertificateFilters {
  status: StatusFilter;
  /** "all" o el nombre del tipo de certificado. */
  type: string;
}

export function filterCertificates(
  certificates: CertificateSummary[],
  { status, type }: CertificateFilters,
): CertificateSummary[] {
  return certificates.filter(
    (certificate) =>
      (status === "all" || certificate.status === status) &&
      (type === "all" || certificate.certificate_type_name === type),
  );
}

export function uniqueTypes(certificates: CertificateSummary[]): string[] {
  return Array.from(
    new Set(certificates.map((certificate) => certificate.certificate_type_name)),
  ).sort((a, b) => a.localeCompare(b));
}
