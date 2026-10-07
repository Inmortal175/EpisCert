"use client";

import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { Download } from "lucide-react";

import { RevokeDialog } from "@/components/admin/certificates/revoke-dialog";
import { PageHeader } from "@/components/admin/page-header";
import { ViewPdfButton } from "@/components/admin/view-pdf-button";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useApiQuery } from "@/lib/api/hooks";
import {
  certificateDownloadUrl,
  fetchCertificatePdf,
  retrieveCertificate,
  type CertificateStatus,
} from "@/lib/api/resources";
import { formatDateTime, shortId } from "@/lib/format";

const STATUS_KEYS: Record<CertificateStatus, string> = {
  issued: "statuses.issued",
  revoked: "statuses.revoked",
};

export default function CertificateDetailPage() {
  const t = useTranslations("Certificates");
  const params = useParams<{ id: string }>();
  const id = params.id;

  const query = useApiQuery(`certificate:${id}`, () =>
    retrieveCertificate(id),
  );

  if (query.isLoading) {
    return <LoadingState />;
  }
  if (query.error || !query.data) {
    return (
      <ErrorState message={query.error ?? undefined} onRetry={query.refetch} />
    );
  }

  const data = query.data;
  const fields: readonly (readonly [string, string])[] = [
    [t("fields.id"), data.id],
    [t("fields.type"), shortId(data.certificate_type_id)],
    [
      t("fields.templateVersion"),
      data.template_version_id ? shortId(data.template_version_id) : "—",
    ],
    [t("fields.issuedAt"), formatDateTime(data.issued_at)],
    [t("fields.expiresAt"), formatDateTime(data.expires_at)],
    [t("fields.sha256"), data.pdf_sha256 ?? "—"],
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("detailTitle")}
        description={t("detailDescription")}
        actions={
          <div className="flex gap-2">
            <ViewPdfButton
              load={() => fetchCertificatePdf(id)}
              fileName={`certificate-${id}.pdf`}
              label={t("view")}
            />
            <Button asChild variant="outline">
              <a href={certificateDownloadUrl(id)} download>
                <Download className="h-4 w-4" />
                {t("download")}
              </a>
            </Button>
            {data.status === "issued" ? (
              <RevokeDialog certificateId={id} onRevoked={query.refetch} />
            ) : null}
          </div>
        }
      />

      {data.status === "revoked" ? (
        <Alert variant="destructive">
          <AlertDescription>{t("revokedNotice")}</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            {t("fields.status")}
            <Badge
              variant={data.status === "revoked" ? "destructive" : "success"}
            >
              {t(STATUS_KEYS[data.status])}
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <dl className="grid gap-3 sm:grid-cols-2">
            {fields.map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="break-all text-sm">{value}</dd>
              </div>
            ))}
          </dl>
        </CardContent>
      </Card>
    </div>
  );
}
