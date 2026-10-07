"use client";

import dynamic from "next/dynamic";
import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";
import {
  AlignCenterHorizontal,
  AlignCenterVertical,
  AlignEndHorizontal,
  AlignEndVertical,
  AlignStartHorizontal,
  AlignStartVertical,
  Minus,
  Plus,
  Trash2,
} from "lucide-react";
import { useEffect, useMemo } from "react";

import { PageHeader } from "@/components/admin/page-header";
import { FieldPalette } from "@/components/admin/templates/editor/field-palette";
import { FormatPanel } from "@/components/admin/templates/editor/format-panel";
import { PlacementsLayer } from "@/components/admin/templates/editor/placements-layer";
import { PreviewDialog } from "@/components/admin/templates/editor/preview-dialog";
import { PublishButton } from "@/components/admin/templates/editor/publish-button";
import { SaveButton } from "@/components/admin/templates/editor/save-button";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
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
  getTemplate,
  getTemplateVersion,
  listFieldDefinitions,
  listPlacements,
} from "@/lib/api/resources";
import {
  fromFieldPlacementRead,
  fromImagePlacementRead,
} from "@/lib/editor/payloads";
import {
  alignBottom,
  alignCenterH,
  alignLeft,
  alignMiddleV,
  alignRight,
  alignTop,
  type Box,
} from "@/lib/editor/tools";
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
  const params = useParams<{ id: string; versionId: string }>();
  const templateId = params.id;
  const versionId = params.versionId;

  const version = useApiQuery(`template-version:${versionId}`, () =>
    getTemplateVersion(versionId),
  );
  const template = useApiQuery(`template:${templateId}`, () =>
    getTemplate(templateId),
  );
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
  const selectedId = useTemplateEditorStore((state) => state.selectedId);
  const removePlacement = useTemplateEditorStore(
    (state) => state.removePlacement,
  );
  const updatePlacement = useTemplateEditorStore(
    (state) => state.updatePlacement,
  );
  const snapStep = useTemplateEditorStore((state) => state.snapStep);
  const setSnapStep = useTemplateEditorStore((state) => state.setSnapStep);

  const ALIGNMENTS = [
    { labelKey: "align.left", apply: alignLeft, Icon: AlignStartVertical },
    { labelKey: "align.centerH", apply: alignCenterH, Icon: AlignCenterHorizontal },
    { labelKey: "align.right", apply: alignRight, Icon: AlignEndVertical },
    { labelKey: "align.top", apply: alignTop, Icon: AlignStartHorizontal },
    { labelKey: "align.middleV", apply: alignMiddleV, Icon: AlignCenterVertical },
    { labelKey: "align.bottom", apply: alignBottom, Icon: AlignEndHorizontal },
  ] as const;

  function alignSelected(apply: (box: Box) => Box) {
    if (!selectedId) {
      return;
    }
    const placement = useTemplateEditorStore
      .getState()
      .placements.find((item) => item.key === selectedId);
    if (!placement) {
      return;
    }
    updatePlacement(
      selectedId,
      apply({
        x_ratio: placement.x_ratio,
        y_ratio: placement.y_ratio,
        w_ratio: placement.w_ratio,
        h_ratio: placement.h_ratio,
      }),
    );
  }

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
        actions={
          <div className="flex items-end gap-2">
            <SaveButton templateVersionId={versionId} readOnly={readOnly} />
            <PreviewDialog templateVersionId={versionId} fields={fields.data ?? []} />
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
          className="flex-1 space-y-2 overflow-auto rounded-lg border bg-muted/20 p-4"
        >
          <div className="flex items-center gap-2">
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

          <div className="flex flex-wrap items-center gap-2">
            {ALIGNMENTS.map(({ labelKey, apply, Icon }) => (
              <Button
                key={labelKey}
                type="button"
                variant="outline"
                size="sm"
                aria-label={t(labelKey)}
                disabled={readOnly || !selectedId}
                onClick={() => alignSelected(apply)}
              >
                <Icon className="h-4 w-4" />
              </Button>
            ))}

            <Select
              value={String(snapStep)}
              onValueChange={(value) => setSnapStep(Number(value))}
            >
              <SelectTrigger className="w-40" aria-label={t("snap.label")}>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="0">{t("snap.off")}</SelectItem>
                <SelectItem value="0.01">{t("snap.p1")}</SelectItem>
                <SelectItem value="0.02">{t("snap.p2")}</SelectItem>
                <SelectItem value="0.05">{t("snap.p5")}</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {version.isLoading ? (
            <LoadingState />
          ) : version.error ? (
            <ErrorState message={version.error} onRetry={version.refetch} />
          ) : (
            <PdfCanvas templateVersionId={versionId}>
              <PlacementsLayer
                fieldLabels={fieldLabels}
                readOnly={readOnly}
              />
            </PdfCanvas>
          )}
        </div>

        <aside className="w-full space-y-4 lg:w-80">
          <FieldPalette fields={fields.data ?? []} readOnly={readOnly} />
          <FormatPanel readOnly={readOnly} />
          {selectedId && !readOnly ? (
            <Button
              type="button"
              variant="outline"
              className="w-full"
              onClick={() => removePlacement(selectedId)}
            >
              <Trash2 className="h-4 w-4" />
              {t("deletePlacement")}
            </Button>
          ) : null}
        </aside>
      </div>
    </div>
  );
}
