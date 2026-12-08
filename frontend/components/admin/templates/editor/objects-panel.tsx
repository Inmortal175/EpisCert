"use client";

import { useTranslations } from "next-intl";
import { ArrowDownToLine, ArrowUpToLine, Trash2 } from "lucide-react";

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { IconButton } from "@/components/ui/icon-button";
import { behaviorOf } from "@/lib/editor/placement-kinds";
import { shortId } from "@/lib/format";
import { cn } from "@/lib/utils";
import {
  useTemplateEditorStore,
  type EditorPlacement,
} from "@/lib/stores/template-editor-store";

/**
 * Lista accesible de objetos del lienzo (equivalente al "object list" del
 * Konva Canvas Editor). Permite seleccionar, reordenar capas y eliminar cada
 * objeto directamente, sin seleccionarlo antes en el lienzo (RN-06.11, T-241).
 */
export function ObjectsPanel({
  fieldLabels = {},
  readOnly = false,
}: {
  fieldLabels?: Record<string, string>;
  readOnly?: boolean;
}) {
  const t = useTranslations("Editor");
  const placements = useTemplateEditorStore((state) => state.placements);
  const selectedKeys = useTemplateEditorStore((state) => state.selectedKeys);
  const select = useTemplateEditorStore((state) => state.select);
  const bringToFront = useTemplateEditorStore((state) => state.bringToFront);
  const sendToBack = useTemplateEditorStore((state) => state.sendToBack);
  const removePlacement = useTemplateEditorStore((state) => state.removePlacement);

  const ordered = [...placements].sort((a, b) => b.z_index - a.z_index);

  function label(placement: EditorPlacement) {
    if (placement.kind === "field" && placement.field_definition_id) {
      return (
        fieldLabels[placement.field_definition_id] ??
        shortId(placement.field_definition_id)
      );
    }
    return t(behaviorOf(placement.kind).labelKey);
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("objectsTitle")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-1">
        {ordered.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("objectsEmpty")}</p>
        ) : (
          ordered.map((placement) => {
            const isSelected = selectedKeys.includes(placement.key);
            return (
              <div
                key={placement.key}
                className={cn(
                  "flex items-center justify-between gap-1 rounded-md border px-2 py-1 text-sm",
                  isSelected && "border-primary bg-accent",
                )}
              >
                <button
                  type="button"
                  className="flex-1 truncate text-left"
                  onClick={() => select(placement.key)}
                >
                  {label(placement)}
                </button>
                <IconButton
                  label={t("bringToFront")}
                  side="top"
                  disabled={readOnly}
                  onClick={() => bringToFront(placement.key)}
                >
                  <ArrowUpToLine className="h-4 w-4" />
                </IconButton>
                <IconButton
                  label={t("sendToBack")}
                  side="top"
                  disabled={readOnly}
                  onClick={() => sendToBack(placement.key)}
                >
                  <ArrowDownToLine className="h-4 w-4" />
                </IconButton>
                <IconButton
                  label={t("deleteObject")}
                  side="top"
                  disabled={readOnly}
                  className="text-destructive hover:text-destructive"
                  onClick={() => removePlacement(placement.key)}
                >
                  <Trash2 className="h-4 w-4" />
                </IconButton>
              </div>
            );
          })
        )}
      </CardContent>
    </Card>
  );
}
