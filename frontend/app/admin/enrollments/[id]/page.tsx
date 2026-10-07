"use client";

import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { useState } from "react";

import { PageHeader } from "@/components/admin/page-header";
import { DataTable, type Column } from "@/components/data/data-table";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { Pagination } from "@/components/data/pagination";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardTitle } from "@/components/ui/card";
import { useApiQuery } from "@/lib/api/hooks";
import {
  listPersonEnrollments,
  retrieveEnrollment,
  type PersonEnrollment,
  type PersonEnrollmentStatus,
} from "@/lib/api/resources";
import { formatDateTime, shortId } from "@/lib/format";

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

  const enrollment = useApiQuery(`enrollment:${id}`, () =>
    retrieveEnrollment(id),
  );
  const people = useApiQuery(`enrollment:${id}:people:${page}`, () =>
    listPersonEnrollments(id, { page }),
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
        <span className="font-mono text-xs">{shortId(row.person_id)}</span>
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
  ];

  return (
    <div className="space-y-6">
      <PageHeader title={t("detailTitle")} description={data.name} />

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

      <h2 className="text-lg font-semibold">{t("people")}</h2>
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
        />
      ) : null}
    </div>
  );
}
