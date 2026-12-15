"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { Send, Upload } from "lucide-react";
import { useState } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { AddParticipantDialog } from "@/components/admin/enrollments/add-participant-dialog";
import { EditEnrollmentDialog } from "@/components/admin/enrollments/edit-enrollment-dialog";
import { ParticipantActions } from "@/components/admin/enrollments/participant-actions";
import { OrderPanel } from "@/components/admin/signing/order-panel";
import { SendEmailsButton } from "@/components/admin/enrollments/send-emails-button";
import { TemplateDownloadButton } from "@/components/admin/enrollments/template-download-button";
import { DataTable, type Column } from "@/components/data/data-table";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { Pagination } from "@/components/data/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useApiQuery } from "@/lib/api/hooks";
import {
  listPersonEnrollments,
  retrieveEnrollment,
  type PersonEnrollment,
  type PersonEnrollmentStatus,
} from "@/lib/api/resources";
import { formatDateTime } from "@/lib/format";

const COUNT_KEYS = [
  "total",
  "pending",
  "issued",
  "error",
  "skipped",
] as const;

const PERSON_STATUS_KEYS: Record<PersonEnrollmentStatus, string> = {
  pending: "personStatuses.pending",
  issued: "personStatuses.issued",
  error: "personStatuses.error",
  skipped: "personStatuses.skipped",
};

export default function EnrollmentDetailPage() {
  const t = useTranslations("Enrollments");
  const params = useParams<{ id: string }>();
  const id = params.id;
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [dni, setDni] = useState("");

  const enrollment = useApiQuery(`enrollment:${id}`, () =>
    retrieveEnrollment(id),
  );

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title"), href: "/admin/enrollments" },
    { label: enrollment.data?.name ?? "Cargando..." },
  ];
  const people = useApiQuery(
    `enrollment:${id}:people:${page}:${pageSize}:${dni}`,
    () => listPersonEnrollments(id, { page, pageSize, dni }),
  );

  if (enrollment.isLoading) {
    return <LoadingState />;
  }
  if (enrollment.error || !enrollment.data) {
    return (
      <ErrorState
        message={enrollment.error ?? undefined}
        onRetry={enrollment.refetch}
      />
    );
  }

  const data = enrollment.data;
  const counts = data.counts ?? {};

  const columns: Column<PersonEnrollment>[] = [
    {
      key: "person",
      header: t("peopleColumns.person"),
      cell: (row) => (
        <div className="space-y-0.5">
          <p className="text-sm font-medium">
            {row.full_name ?? t("peopleColumns.unresolved")}
          </p>
          <p className="font-mono text-xs text-muted-foreground">
            {row.dni ?? "—"}
          </p>
        </div>
      ),
    },
    {
      key: "sourceRow",
      header: t("peopleColumns.sourceRow"),
      cell: (row) => row.source_row ?? "—",
    },
    {
      key: "status",
      header: t("peopleColumns.status"),
      cell: (row) => (
        <Badge variant={row.status === "error" ? "destructive" : "secondary"}>
          {t(PERSON_STATUS_KEYS[row.status])}
        </Badge>
      ),
    },
    {
      key: "error",
      header: t("peopleColumns.error"),
      cell: (row) => row.error_message ?? "—",
    },
    {
      key: "actions",
      header: t("peopleColumns.actions"),
      cell: (row) => (
        <ParticipantActions
          enrollmentId={id}
          certificateTypeId={data.certificate_type_id}
          personEnrollment={row}
          onChanged={people.refetch}
        />
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("detailTitle")}
        description={data.name}
        breadcrumbs={breadcrumbs}
        actions={
          <div className="flex flex-wrap gap-2">
            <EditEnrollmentDialog
              enrollment={data}
              onUpdated={enrollment.refetch}
            />
            <TemplateDownloadButton
              enrollmentId={id}
              certificateTypeId={data.certificate_type_id}
            />
            <AddParticipantDialog
              enrollmentId={id}
              certificateTypeId={data.certificate_type_id}
              onAdded={people.refetch}
            />
            <Button asChild variant="outline" size="sm">
              <Link href={`/admin/enrollments/${id}/upload`}>
                <Upload className="mr-2 h-4 w-4" />
                {t("actions.upload")}
              </Link>
            </Button>
            <Button asChild size="sm">
              <Link href={`/admin/enrollments/${id}/issue`}>
                <Send className="mr-2 h-4 w-4" />
                {t("actions.issue")}
              </Link>
            </Button>
            <SendEmailsButton enrollmentId={id} issuedCount={counts.issued ?? 0} />
          </div>
        }
      />

      <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-5">
        {COUNT_KEYS.map((key) => (
          <Card key={key}>
            <CardContent className="p-4">
              <p className="text-xs text-muted-foreground">
                {t(`counts.${key}`)}
              </p>
              <CardTitle className="mt-1 text-2xl tabular-nums">
                {counts[key] ?? 0}
              </CardTitle>
            </CardContent>
          </Card>
        ))}
      </div>

      <p className="text-sm text-muted-foreground">
        {formatDateTime(data.created_at)}
      </p>

      <OrderPanel enrollmentId={id} />

      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">{t("people")}</h2>
        <Input
          type="search"
          inputMode="numeric"
          maxLength={20}
          className="w-full sm:w-64"
          aria-label={t("searchDni")}
          placeholder={t("searchDni")}
          value={dni}
          onChange={(event) => {
            setDni(event.target.value.trim());
            setPage(1);
          }}
        />
      </div>
      <DataTable
        columns={columns}
        rows={people.data?.results ?? []}
        getRowKey={(row) => row.id}
        isLoading={people.isLoading}
        error={people.error}
        onRetry={people.refetch}
      />
      {!people.isLoading && !people.error ? (
        <Pagination
          page={page}
          totalPages={people.data?.total_pages ?? 1}
          onPageChange={setPage}
          pageSize={pageSize}
          onPageSizeChange={(size) => {
            setPageSize(size);
            setPage(1);
          }}
        />
      ) : null}
    </div>
  );
}
