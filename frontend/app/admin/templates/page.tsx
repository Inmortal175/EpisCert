"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { Plus } from "lucide-react";
import { useState } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { EditTemplateDialog } from "@/components/admin/templates/edit-template-dialog";
import { DataTable, type Column } from "@/components/data/data-table";
import { Pagination } from "@/components/data/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useApiQuery } from "@/lib/api/hooks";
import {
  listCertificateTypes,
  listTemplates,
  type Template,
} from "@/lib/api/resources";

export default function TemplatesPage() {
  const t = useTranslations("Templates");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title") },
  ];

  const templates = useApiQuery(`templates:${page}:${pageSize}`, () =>
    listTemplates({ page, pageSize }),
  );
  const types = useApiQuery("certificate-types:options", () =>
    listCertificateTypes({ pageSize: 100 }),
  );

  const typeName = (id: string) =>
    types.data?.results?.find((item) => item.id === id)?.name ?? id;

  const columns: Column<Template>[] = [
    {
      key: "name",
      header: t("columns.name"),
      cell: (row) => (
        <Link
          href={`/admin/templates/${row.id}`}
          className="font-medium underline-offset-4 hover:underline"
        >
          {row.name}
        </Link>
      ),
    },
    {
      key: "type",
      header: t("columns.type"),
      cell: (row) => typeName(row.certificate_type_id),
    },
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
        <EditTemplateDialog template={row} onUpdated={templates.refetch} />
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("title")}
        description={t("description")}
        breadcrumbs={breadcrumbs}
        actions={
          <Button asChild>
            <Link href="/admin/templates/new">
              <Plus className="h-4 w-4" />
              {t("new")}
            </Link>
          </Button>
        }
      />

      <DataTable
        columns={columns}
        rows={templates.data?.results ?? []}
        getRowKey={(row) => row.id}
        isLoading={templates.isLoading}
        error={templates.error}
        onRetry={templates.refetch}
      />

      {!templates.isLoading && !templates.error ? (
        <Pagination
          page={page}
          totalPages={templates.data?.total_pages ?? 1}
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
