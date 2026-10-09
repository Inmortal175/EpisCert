"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { Eye } from "lucide-react";
import { useState } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { DataTable, type Column } from "@/components/data/data-table";
import { Pagination } from "@/components/data/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useApiQuery } from "@/lib/api/hooks";
import {
  listCertificates,
  type Certificate,
  type CertificateStatus,
} from "@/lib/api/resources";
import { formatDateTime, shortId } from "@/lib/format";

type StatusFilter = "all" | CertificateStatus;

const STATUS_KEYS: Record<CertificateStatus, string> = {
  issued: "statuses.issued",
  revoked: "statuses.revoked",
};

export default function CertificatesPage() {
  const t = useTranslations("Certificates");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title") },
  ];

  const query = useApiQuery(`certificates:${page}:${pageSize}:${statusFilter}`, () =>
    listCertificates({
      page,
      pageSize,
      status: statusFilter === "all" ? undefined : statusFilter,
    }),
  );

  const columns: Column<Certificate>[] = [
    {
      key: "holder",
      header: t("columns.holder"),
      cell: (row) => row.full_name ?? "—",
    },
    {
      key: "type",
      header: t("columns.type"),
      cell: (row) => row.certificate_type_name,
    },
    {
      key: "code",
      header: t("columns.code"),
      cell: (row) => (
        <span className="font-mono text-xs">
          {row.certificate_code ?? shortId(row.id)}
        </span>
      ),
    },
    {
      key: "status",
      header: t("columns.status"),
      cell: (row) => (
        <Badge variant={row.status === "revoked" ? "destructive" : "success"}>
          {t(STATUS_KEYS[row.status])}
        </Badge>
      ),
    },
    {
      key: "issuedAt",
      header: t("columns.issuedAt"),
      cell: (row) => formatDateTime(row.issued_at),
    },
    {
      key: "actions",
      header: t("columns.actions"),
      cell: (row) => (
        <Button asChild variant="ghost" size="sm">
          <Link href={`/admin/certificates/${row.id}`}>
            <Eye className="h-4 w-4" />
            {t("view")}
          </Link>
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader title={t("title")} description={t("description")} breadcrumbs={breadcrumbs} />

      <Select
        value={statusFilter}
        onValueChange={(value) => {
          setStatusFilter(value as StatusFilter);
          setPage(1);
        }}
      >
        <SelectTrigger className="w-48">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">{t("filter.all")}</SelectItem>
          <SelectItem value="issued">{t("filter.issued")}</SelectItem>
          <SelectItem value="revoked">{t("filter.revoked")}</SelectItem>
        </SelectContent>
      </Select>

      <DataTable
        columns={columns}
        rows={query.data?.results ?? []}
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
