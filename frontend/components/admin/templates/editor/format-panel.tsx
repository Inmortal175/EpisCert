"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { QrPropertiesPanel } from "@/components/admin/templates/editor/qr-properties-panel";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";
import {
  ALIGNMENTS,
  FONT_FAMILIES,
  OVERFLOWS,
  VALIGNMENTS,
  paragraphFormatSchema,
  type ParagraphFormatValues,
} from "@/lib/validation";

const ALIGN_LABELS: Record<string, string> = {
  left: "format.alignLeft",
  center: "format.alignCenter",
  right: "format.alignRight",
  justify: "format.alignJustify",
};

const VALIGN_LABELS: Record<string, string> = {
  top: "format.valignTop",
  middle: "format.valignMiddle",
  bottom: "format.valignBottom",
};

const OVERFLOW_LABELS: Record<string, string> = {
  clip: "format.overflowClip",
  shrink: "format.overflowShrink",
  wrap: "format.overflowWrap",
};

function FieldRow({
  id,
  label,
  children,
}: {
  id: string;
  label: string;
  children: ReactNode;
}) {
  return (
    <div className="space-y-1">
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {label}
      </Label>
      {children}
    </div>
  );
}

export function FormatPanel({ readOnly = false }: { readOnly?: boolean }) {
  const t = useTranslations("Editor");
  const placements = useTemplateEditorStore((state) => state.placements);
  const selectedId = useTemplateEditorStore((state) => state.selectedId);
  const updatePlacement = useTemplateEditorStore(
    (state) => state.updatePlacement,
  );
  const pdfSize = useTemplateEditorStore((state) => state.pdfSize);

  // RN-06.13: cada tipo de objeto muestra su propio panel de propiedades.
  const qr = placements.find(
    (placement) => placement.key === selectedId && placement.kind === "qr",
  );
  if (qr && pdfSize) {
    return <QrPropertiesPanel placement={qr} page={pdfSize} readOnly={readOnly} />;
  }

  const selected = placements.find(
    (placement) => placement.key === selectedId && placement.kind === "field",
  );

  if (!selected || !selected.paragraph_format) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">{t("formatTitle")}</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            {t("selectPlacement")}
          </p>
        </CardContent>
      </Card>
    );
  }

  const format = selected.paragraph_format;

  function patch(partial: Partial<ParagraphFormatValues>) {
    const candidate = { ...format, ...partial };
    const parsed = paragraphFormatSchema.safeParse(candidate);
    if (parsed.success && selected) {
      updatePlacement(selected.key, { paragraph_format: parsed.data });
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("formatTitle")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <FieldRow id="align" label={t("format.align")}>
          <Select
            value={format.align}
            disabled={readOnly}
            onValueChange={(value) =>
              patch({ align: value as ParagraphFormatValues["align"] })
            }
          >
            <SelectTrigger id="align" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {ALIGNMENTS.map((value) => (
                <SelectItem key={value} value={value}>
                  {t(ALIGN_LABELS[value])}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </FieldRow>

        <FieldRow id="valign" label={t("format.valign")}>
          <Select
            value={format.valign}
            disabled={readOnly}
            onValueChange={(value) =>
              patch({ valign: value as ParagraphFormatValues["valign"] })
            }
          >
            <SelectTrigger id="valign" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {VALIGNMENTS.map((value) => (
                <SelectItem key={value} value={value}>
                  {t(VALIGN_LABELS[value])}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </FieldRow>

        <FieldRow id="font-family" label={t("format.fontFamily")}>
          <Select
            value={format.font_family}
            disabled={readOnly}
            onValueChange={(value) =>
              patch({ font_family: value as ParagraphFormatValues["font_family"] })
            }
          >
            <SelectTrigger id="font-family" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {FONT_FAMILIES.map((value) => (
                <SelectItem key={value} value={value}>
                  {value}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </FieldRow>

        <FieldRow id="font-size" label={t("format.fontSize")}>
          <Input
            id="font-size"
            type="number"
            min={4}
            max={144}
            value={format.font_size_pt}
            disabled={readOnly}
            onChange={(event) =>
              patch({ font_size_pt: Number(event.target.value) })
            }
          />
        </FieldRow>

        <FieldRow id="color" label={t("format.color")}>
          <Input
            id="color"
            type="color"
            value={format.color_hex}
            disabled={readOnly}
            onChange={(event) => patch({ color_hex: event.target.value })}
          />
        </FieldRow>

        <FieldRow id="line-height" label={t("format.lineHeight")}>
          <Input
            id="line-height"
            type="number"
            min={0.8}
            max={3}
            step={0.1}
            value={format.line_height}
            disabled={readOnly}
            onChange={(event) =>
              patch({ line_height: Number(event.target.value) })
            }
          />
        </FieldRow>

        <FieldRow id="overflow" label={t("format.overflow")}>
          <Select
            value={format.overflow}
            disabled={readOnly}
            onValueChange={(value) =>
              patch({ overflow: value as ParagraphFormatValues["overflow"] })
            }
          >
            <SelectTrigger id="overflow" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {OVERFLOWS.map((value) => (
                <SelectItem key={value} value={value}>
                  {t(OVERFLOW_LABELS[value])}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </FieldRow>

        <div className="flex items-center gap-2">
          <input
            id="uppercase"
            type="checkbox"
            className="h-4 w-4 rounded border-input"
            checked={format.uppercase}
            disabled={readOnly}
            onChange={(event) => patch({ uppercase: event.target.checked })}
          />
          <Label htmlFor="uppercase">{t("format.uppercase")}</Label>
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <input
              id="bold"
              type="checkbox"
              className="h-4 w-4 rounded border-input"
              checked={format.bold}
              disabled={readOnly}
              onChange={(event) => patch({ bold: event.target.checked })}
            />
            <Label htmlFor="bold">{t("format.bold")}</Label>
          </div>
          <div className="flex items-center gap-2">
            <input
              id="italic"
              type="checkbox"
              className="h-4 w-4 rounded border-input"
              checked={format.italic}
              disabled={readOnly}
              onChange={(event) => patch({ italic: event.target.checked })}
            />
            <Label htmlFor="italic">{t("format.italic")}</Label>
          </div>
          <div className="flex items-center gap-2">
            <input
              id="underline"
              type="checkbox"
              className="h-4 w-4 rounded border-input"
              checked={format.underline}
              disabled={readOnly}
              onChange={(event) => patch({ underline: event.target.checked })}
            />
            <Label htmlFor="underline">{t("format.underline")}</Label>
          </div>
        </div>

        <FieldRow id="prefix" label={t("format.prefix")}>
          <Input
            id="prefix"
            maxLength={50}
            value={format.prefix}
            disabled={readOnly}
            onChange={(event) => patch({ prefix: event.target.value })}
          />
        </FieldRow>

        <FieldRow id="suffix" label={t("format.suffix")}>
          <Input
            id="suffix"
            maxLength={50}
            value={format.suffix}
            disabled={readOnly}
            onChange={(event) => patch({ suffix: event.target.value })}
          />
        </FieldRow>

        <FieldRow id="date-format" label={t("format.dateFormat")}>
          <Input
            id="date-format"
            maxLength={30}
            value={format.date_format}
            disabled={readOnly}
            onChange={(event) => patch({ date_format: event.target.value })}
          />
        </FieldRow>
      </CardContent>
    </Card>
  );
}
