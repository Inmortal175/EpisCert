"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { Eye, Plus } from "lucide-react";
import { useState } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { DataTable, type Column } from "@/components/data/data-table";
import { Pagination } from "@/components/data/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useApiQuery } from "@/lib/api/hooks";
import {
  listEnrollments,
  type Enrollment,
  type EnrollmentStatus,
} from "@/lib/api/resources";
import { formatDateTime } from "@/lib/format";

const STATUS_KEYS: Record<EnrollmentStatus, string> = {
  draft: "statuses.draft",
  ready: "statuses.ready",
  issuing: "statuses.issuing",
  issued: "statuses.issued",
  archived: "statuses.archived",
};

const VARIANT: Record<
  EnrollmentStatus,
  "default" | "secondary" | "success" | "outline"
> = {
  draft: "secondary",
  ready: "default",
  issuing: "outline",
  issued: "success",
  archived: "secondary",
};

export default function EnrollmentsPage() {
  const t = useTranslations("Enrollments");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title") },
  ];

  const query = useApiQuery(`enrollments:${page}:${pageSize}`, () =>
    listEnrollments({ page, pageSize }),
  );

  const columns: Column<Enrollment>[] = [
    { key: "name", header: t("columns.name"), cell: (row) => row.name },
    {
      key: "type",
      header: t("columns.type"),
      cell: (row) => row.certificate_type_name,
    },
    {
      key: "status",
      header: t("columns.status"),
      cell: (row) => (
        <Badge variant={VARIANT[row.status]}>
          {t(STATUS_KEYS[row.status])}
        </Badge>
      ),
    },
    {
      key: "createdAt",
      header: t("columns.createdAt"),
      cell: (row) => formatDateTime(row.created_at),
    },
    {
      key: "actions",
      header: t("columns.actions"),
      cell: (row) => (
        <Button asChild variant="ghost" size="sm">
          <Link href={`/admin/enrollments/${row.id}`}>
            <Eye className="h-4 w-4" />
            {t("view")}
          </Link>
        </Button>
      ),
    },
  ];

  const rows = query.data?.results ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("title")}
        description={t("description")}
        breadcrumbs={breadcrumbs}
        actions={
          <Button asChild>
            <Link href="/admin/enrollments/new">
              <Plus className="mr-2 h-4 w-4" />
              {t("createShort")}
            </Link>
          </Button>
        }
      />

      <DataTable
        columns={columns}
        rows={rows}
        getRowKey={(row) => row.id}
        isLoading={query.isLoading}
        error={query.error}
        onRetry={query.refetch}
      />

      {!query.isLoading && !query.error ? (
        <Pagination
          page={page}
          totalPages={query.data?.total_pages ?? 1}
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
