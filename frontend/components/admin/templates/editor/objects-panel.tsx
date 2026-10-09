"use client";

import { useTranslations } from "next-intl";
import { ArrowDownToLine, ArrowUpToLine } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { shortId } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

/**
 * Lista accesible de objetos del lienzo (equivalente al "object list" del
 * Konva Canvas Editor). Permite seleccionar y reordenar capas.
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

  const ordered = [...placements].sort((a, b) => b.z_index - a.z_index);

  function label(kind: string, fieldId?: string, key?: string) {
    if (kind === "image") {
      return t("objectImage");
    }
    if (fieldId) {
      return fieldLabels[fieldId] ?? shortId(fieldId);
    }
    return key ? shortId(key) : t("objectField");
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
                  "flex items-center justify-between gap-2 rounded-md border px-2 py-1 text-sm",
                  isSelected && "border-primary bg-accent",
                )}
              >
                <button
                  type="button"
                  className="flex-1 truncate text-left"
                  onClick={() => select(placement.key)}
                >
                  {label(
                    placement.kind,
                    placement.field_definition_id,
                    placement.key,
                  )}
                </button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label={t("bringToFront")}
                  disabled={readOnly}
                  onClick={() => bringToFront(placement.key)}
                >
                  <ArrowUpToLine className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label={t("sendToBack")}
                  disabled={readOnly}
                  onClick={() => sendToBack(placement.key)}
                >
                  <ArrowDownToLine className="h-4 w-4" />
                </Button>
              </div>
            );
          })
        )}
      </CardContent>
    </Card>
  );
}
