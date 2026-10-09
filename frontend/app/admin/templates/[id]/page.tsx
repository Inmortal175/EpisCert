"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { History, Pencil, Trash2 } from "lucide-react";

import { NewVersionDialog } from "@/components/admin/templates/new-version-dialog";
import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { ViewPdfButton } from "@/components/admin/view-pdf-button";
import { DataTable, type Column } from "@/components/data/data-table";
import { ErrorState } from "@/components/data/error-state";
import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  activateTemplateVersion,
  deleteTemplateVersion,
  fetchTemplateVersionPdf,
  getTemplate,
  listTemplateVersions,
  type TemplateVersion,
} from "@/lib/api/resources";
import { formatDateTime } from "@/lib/format";

export default function TemplateVersionsPage() {
  const t = useTranslations("Templates");
  const params = useParams<{ id: string }>();
  const templateId = params.id;

  const templateQuery = useApiQuery(`template:${templateId}`, () =>
    getTemplate(templateId),
  );
  const query = useApiQuery(`template-versions:${templateId}`, () =>
    listTemplateVersions(templateId),
  );
  const remove = useApiMutation(deleteTemplateVersion);
  const activate = useApiMutation(activateTemplateVersion);

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title"), href: "/admin/templates" },
    { label: templateQuery.data?.name ?? "Cargando..." },
  ];

  const columns: Column<TemplateVersion>[] = [
    {
      key: "version",
      header: t("columns.version"),
      cell: (row) => <span className="font-mono text-xs">v{row.version}</span>,
    },
    {
      key: "state",
      header: t("columns.state"),
      cell: (row) =>
        row.published_at ? (
          row.is_active ? (
            <Badge variant="success">{t("states.current")}</Badge>
          ) : (
            <Badge variant="secondary">{t("states.published")}</Badge>
          )
        ) : (
          <Badge variant="secondary">{t("states.draft")}</Badge>
        ),
    },
    {
      key: "pages",
      header: t("columns.pages"),
      cell: (row) => row.page_count,
    },
    {
      key: "publishedAt",
      header: t("columns.publishedAt"),
      cell: (row) => formatDateTime(row.published_at),
    },
    {
      key: "actions",
      header: t("columns.actions"),
      cell: (row) => (
        <div className="flex gap-1">
          <Button asChild variant="ghost" size="sm">
            <Link href={`/admin/templates/${templateId}/versions/${row.id}`}>
              <Pencil className="h-4 w-4" />
              {t("edit")}
            </Link>
          </Button>
          <ViewPdfButton
            load={() => fetchTemplateVersionPdf(row.id)}
            fileName={`version-${row.version}.pdf`}
            label={t("viewPdf")}
          />
          {row.published_at !== null && !row.is_active ? (
            <ConfirmDialog
              trigger={
                <Button variant="ghost" size="sm">
                  <History className="h-4 w-4" />
                  {t("activate")}
                </Button>
              }
              title={t("activateTitle")}
              description={t("activateDescription", { version: row.version })}
              confirmLabel={t("activate")}
              isPending={activate.isLoading}
              onConfirm={async () => {
                try {
                  await activate.mutate(row.id);
                  query.refetch();
                } catch {
                  // el error se refleja en activate.error
                }
              }}
            />
          ) : null}
          {row.published_at === null ? (
            <ConfirmDialog
              destructive
              trigger={
                <Button variant="ghost" size="sm">
                  <Trash2 className="h-4 w-4" />
                  {t("delete")}
                </Button>
              }
              title={t("deleteTitle")}
              description={t("deleteDescription", { version: row.version })}
              confirmLabel={t("delete")}
              isPending={remove.isLoading}
              onConfirm={async () => {
                try {
                  await remove.mutate(row.id);
                  query.refetch();
                } catch {
                  // el error se refleja en remove.error
                }
              }}
            />
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("versionsTitle")}
        description={t("versionsDescription")}
        breadcrumbs={breadcrumbs}
        actions={<NewVersionDialog templateId={templateId} />}
      />

      {remove.error ? <ErrorState message={remove.error} /> : null}
      {activate.error ? <ErrorState message={activate.error} /> : null}

      <DataTable
        columns={columns}
        rows={query.data ?? []}
        getRowKey={(row) => row.id}
        isLoading={query.isLoading}
        error={query.error}
        onRetry={query.refetch}
      />
    </div>
  );
}
