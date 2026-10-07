"use client";

import { useTranslations } from "next-intl";
import { Plus } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { FieldDefinition } from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import { DEFAULT_PARAGRAPH_FORMAT } from "@/lib/validation";

export function FieldPalette({
  fields,
  readOnly = false,
}: {
  fields: FieldDefinition[];
  readOnly?: boolean;
}) {
  const t = useTranslations("Editor");
  const placements = useTemplateEditorStore((state) => state.placements);
  const addPlacement = useTemplateEditorStore((state) => state.addPlacement);
  const page = useTemplateEditorStore((state) => state.page);

  const placedFieldIds = new Set(
    placements.map((placement) => placement.field_definition_id),
  );
  const available = fields.filter((field) => !placedFieldIds.has(field.id));

  function addField(field: FieldDefinition) {
    addPlacement({
      kind: "field",
      page,
      x_ratio: 0.1,
      y_ratio: 0.4,
      w_ratio: 0.8,
      h_ratio: 0.05,
      z_index: 0,
      field_definition_id: field.id,
      paragraph_format: { ...DEFAULT_PARAGRAPH_FORMAT },
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("paletteTitle")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {available.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("paletteEmpty")}</p>
        ) : (
          available.map((field) => (
            <div
              key={field.id}
              className="flex items-center justify-between gap-2"
            >
              <span className="truncate text-sm">{field.label || field.key}</span>
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={readOnly}
                onClick={() => addField(field)}
              >
                <Plus className="h-4 w-4" />
                {t("addField")}
              </Button>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}
