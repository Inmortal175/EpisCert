"use client";

import { useTranslations } from "next-intl";
import { useState, type FormEvent } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { DataTable, type Column } from "@/components/data/data-table";
import { Pagination } from "@/components/data/pagination";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApiQuery } from "@/lib/api/hooks";
import { listAuditLogs, type AuditLog } from "@/lib/api/resources";
import { formatDateTime } from "@/lib/format";

export default function AuditPage() {
  const t = useTranslations("Audit");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [action, setAction] = useState("");
  const [entityType, setEntityType] = useState("");
  const [applied, setApplied] = useState({ action: "", entityType: "" });

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title") },
  ];

  const query = useApiQuery(
    `audit:${page}:${pageSize}:${applied.action}:${applied.entityType}`,
    () =>
      listAuditLogs({
        page,
        pageSize,
        action: applied.action || undefined,
        entityType: applied.entityType || undefined,
      }),
  );

  function handleFilter(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    setApplied({ action, entityType });
  }

  const columns: Column<AuditLog>[] = [
    {
      key: "createdAt",
      header: t("columns.createdAt"),
      cell: (row) => formatDateTime(row.created_at),
    },
    { key: "action", header: t("columns.action"), cell: (row) => row.action },
    {
      key: "entityType",
      header: t("columns.entityType"),
      cell: (row) => row.entity_type ?? "—",
    },
    {
      key: "actor",
      header: t("columns.actor"),
      cell: (row) => row.actor ?? "—",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader title={t("title")} description={t("description")} breadcrumbs={breadcrumbs} />

      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={handleFilter}
      >
        <div className="space-y-1">
          <Label htmlFor="action">{t("filters.action")}</Label>
          <Input
            id="action"
            value={action}
            onChange={(event) => setAction(event.target.value)}
          />
        </div>
        <div className="space-y-1">
          <Label htmlFor="entity-type">{t("filters.entityType")}</Label>
          <Input
            id="entity-type"
            value={entityType}
            onChange={(event) => setEntityType(event.target.value)}
          />
        </div>
        <Button type="submit">{t("filters.apply")}</Button>
      </form>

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
