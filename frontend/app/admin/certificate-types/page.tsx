"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { Pencil, Plus, Power } from "lucide-react";
import { useState } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { DataTable, type Column } from "@/components/data/data-table";
import { ErrorState } from "@/components/data/error-state";
import { Pagination } from "@/components/data/pagination";
import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  deactivateCertificateType,
  listCertificateTypes,
  type CertificateType,
} from "@/lib/api/resources";

type ActiveFilter = "all" | "active" | "inactive";

export default function CertificateTypesPage() {
  const t = useTranslations("CertificateTypes");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [activeFilter, setActiveFilter] = useState<ActiveFilter>("all");

  const active =
    activeFilter === "all" ? undefined : activeFilter === "active";

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title") },
  ];

  const query = useApiQuery(
    `certificate-types:${page}:${pageSize}:${activeFilter}`,
    () => listCertificateTypes({ page, pageSize, active }),
  );

  const deactivate = useApiMutation(deactivateCertificateType);

  const columns: Column<CertificateType>[] = [
    {
      key: "code",
      header: t("columns.code"),
      cell: (row) => <span className="font-mono text-xs">{row.code}</span>,
    },
    { key: "name", header: t("columns.name"), cell: (row) => row.name },
    {
      key: "active",
      header: t("columns.active"),
      cell: (row) =>
        row.active ? (
          <Badge variant="success">{t("active")}</Badge>
        ) : (
          <Badge variant="secondary">{t("inactive")}</Badge>
        ),
    },
    {
      key: "actions",
      header: t("columns.actions"),
      cell: (row) => (
        <div className="flex gap-1">
          <Button asChild variant="ghost" size="sm">
            <Link href={`/admin/certificate-types/${row.id}/edit`}>
              <Pencil className="h-4 w-4" />
              {t("edit")}
            </Link>
          </Button>
          {row.active ? (
            <ConfirmDialog
              destructive
              trigger={
                <Button variant="ghost" size="sm">
                  <Power className="h-4 w-4" />
                  {t("deactivate")}
                </Button>
              }
              title={t("deactivateTitle")}
              description={t("deactivateDescription", { name: row.name })}
              confirmLabel={t("deactivate")}
              isPending={deactivate.isLoading}
              onConfirm={async () => {
                try {
                  await deactivate.mutate(row.id);
                  query.refetch();
                } catch {
                  // el error se refleja en deactivate.error
                }
              }}
            />
          ) : null}
        </div>
      ),
    },
  ];

  const rows = query.data?.results ?? [];
  const totalPages = query.data?.total_pages ?? 1;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("title")}
        description={t("description")}
        breadcrumbs={breadcrumbs}
        actions={
          <Button asChild>
            <Link href="/admin/certificate-types/new">
              <Plus className="h-4 w-4" />
              {t("new")}
            </Link>
          </Button>
        }
      />

      <Select
        value={activeFilter}
        onValueChange={(value) => {
          setActiveFilter(value as ActiveFilter);
          setPage(1);
        }}
      >
        <SelectTrigger className="w-48">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">{t("filter.all")}</SelectItem>
          <SelectItem value="active">{t("filter.active")}</SelectItem>
          <SelectItem value="inactive">{t("filter.inactive")}</SelectItem>
        </SelectContent>
      </Select>

      {deactivate.error ? <ErrorState message={deactivate.error} /> : null}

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
          totalPages={totalPages}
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
