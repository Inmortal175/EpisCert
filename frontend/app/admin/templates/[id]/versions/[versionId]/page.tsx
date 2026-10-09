"use client";

import dynamic from "next/dynamic";
import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { Minus, Plus } from "lucide-react";
import { useEffect, useMemo } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { AssetPalette } from "@/components/admin/templates/editor/asset-palette";
import { EditorToolbar } from "@/components/admin/templates/editor/editor-toolbar";
import { FieldPalette } from "@/components/admin/templates/editor/field-palette";
import { FormatPanel } from "@/components/admin/templates/editor/format-panel";
import { ObjectsPanel } from "@/components/admin/templates/editor/objects-panel";
import { PlacementsLayer } from "@/components/admin/templates/editor/placements-layer";
import { PreviewDialog } from "@/components/admin/templates/editor/preview-dialog";
import { PublishButton } from "@/components/admin/templates/editor/publish-button";
import { SaveButton } from "@/components/admin/templates/editor/save-button";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { Button } from "@/components/ui/button";
import { useApiQuery } from "@/lib/api/hooks";
import {
  getTemplate,
  getTemplateVersion,
  listFieldDefinitions,
  listPlacements,
} from "@/lib/api/resources";
import {
  fromFieldPlacementRead,
  fromImagePlacementRead,
} from "@/lib/editor/payloads";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

const PdfCanvas = dynamic(
  () =>
    import("@/components/admin/templates/editor/pdf-canvas").then(
      (mod) => mod.PdfCanvas,
    ),
  { ssr: false },
);

export default function TemplateEditorPage() {
  const t = useTranslations("Editor");
  const tTemplates = useTranslations("Templates");
  const params = useParams<{ id: string; versionId: string }>();
  const templateId = params.id;
  const versionId = params.versionId;

  const version = useApiQuery(`template-version:${versionId}`, () =>
    getTemplateVersion(versionId),
  );
  const template = useApiQuery(`template:${templateId}`, () =>
    getTemplate(templateId),
  );

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: tTemplates("title"), href: "/admin/templates" },
    { label: template.data?.name ?? "Cargando...", href: `/admin/templates/${templateId}` },
    { label: `v${version.data?.version ?? ""}` },
  ];
  const certificateTypeId = template.data?.certificate_type_id;
  const fields = useApiQuery(`fields:${certificateTypeId ?? ""}`, () =>
    certificateTypeId
      ? listFieldDefinitions(certificateTypeId)
      : Promise.resolve([]),
  );
  const placements = useApiQuery(`placements:${versionId}`, () =>
    listPlacements(versionId),
  );

  const initialize = useTemplateEditorStore((state) => state.initialize);
  const page = useTemplateEditorStore((state) => state.page);
  const zoom = useTemplateEditorStore((state) => state.zoom);
  const setPage = useTemplateEditorStore((state) => state.setPage);
  const setZoom = useTemplateEditorStore((state) => state.setZoom);

  useEffect(() => {
    if (!placements.data) {
      return;
    }
    const list = [
      ...(placements.data.field_placements ?? []).map(fromFieldPlacementRead),
      ...(placements.data.image_placements ?? []).map(fromImagePlacementRead),
    ];
    initialize({ templateVersionId: versionId, placements: list });
  }, [placements.data, versionId, initialize]);

  const fieldLabels = useMemo(
    () =>
      Object.fromEntries(
        (fields.data ?? []).map((field) => [field.id, field.key]),
      ),
    [fields.data],
  );

  const readOnly = version.data?.published_at != null;
  const totalPages = useMemo(() => {
    const all = [
      ...(placements.data?.field_placements ?? []),
      ...(placements.data?.image_placements ?? []),
    ];
    return Math.max(1, ...all.map((placement) => placement.page));
  }, [placements.data]);

  return (
    <div className="space-y-4">
      <PageHeader
        title={t("title")}
        description={t("description")}
        breadcrumbs={breadcrumbs}
        actions={
          <div className="flex items-end gap-2">
            <SaveButton templateVersionId={versionId} readOnly={readOnly} />
            <PreviewDialog
              templateVersionId={versionId}
              fields={fields.data ?? []}
            />
            <PublishButton
              templateVersionId={versionId}
              readOnly={readOnly}
              onPublished={version.refetch}
            />
          </div>
        }
      />

      {readOnly ? (
        <p role="status" className="rounded-md bg-muted px-3 py-2 text-sm">
          {t("readOnly")}
        </p>
      ) : null}

      <p className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-800 lg:hidden">
        {t("mobileNotice")}
      </p>

      <div className="flex flex-col gap-4 lg:flex-row">
        <div
          role="group"
          aria-label={t("canvasLabel")}
          className="flex-1 space-y-3 overflow-auto rounded-lg border bg-slate-200 p-8 dark:bg-slate-900/60"
        >
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              aria-label={t("zoomIn")}
              onClick={() => setZoom(zoom + 0.1)}
            >
              <Plus className="h-4 w-4" />
              {t("zoomIn")}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              aria-label={t("zoomOut")}
              onClick={() => setZoom(Math.max(0.2, zoom - 0.1))}
            >
              <Minus className="h-4 w-4" />
              {t("zoomOut")}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page <= 1}
              aria-label={t("prevPage")}
              onClick={() => setPage(page - 1)}
            >
              {t("prevPage")}
            </Button>
            <span className="text-sm text-muted-foreground">
              {t("pageOf", { page, total: totalPages })}
            </span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              aria-label={t("nextPage")}
              onClick={() => setPage(page + 1)}
            >
              {t("nextPage")}
            </Button>
          </div>

          <EditorToolbar readOnly={readOnly} />

          {version.isLoading ? (
            <LoadingState />
          ) : version.error ? (
            <ErrorState message={version.error} onRetry={version.refetch} />
          ) : (
            <div className="flex justify-center">
              <PdfCanvas templateVersionId={versionId}>
                <PlacementsLayer
                  fieldLabels={fieldLabels}
                  readOnly={readOnly}
                />
              </PdfCanvas>
            </div>
          )}
        </div>

        <aside className="w-full space-y-4 lg:w-80">
          <FieldPalette fields={fields.data ?? []} readOnly={readOnly} />
          <AssetPalette readOnly={readOnly} />
          <ObjectsPanel fieldLabels={fieldLabels} readOnly={readOnly} />
          <FormatPanel readOnly={readOnly} />
        </aside>
      </div>
    </div>
  );
}
