"use client";

import { useTranslations } from "next-intl";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  MIN_QR_SIDE_CM,
  isQrTooSmall,
  qrBoxForSide,
  qrSideCm,
  type PageSizePt,
} from "@/lib/editor/placement-kinds";
import {
  useTemplateEditorStore,
  type EditorPlacement,
} from "@/lib/stores/template-editor-store";

const PT_PER_CM = 72 / 2.54;

function toCm(ratio: number, sizePt: number): number {
  return Math.round(((ratio * sizePt) / PT_PER_CM) * 100) / 100;
}

/**
 * Propiedades propias del QR (RN-06.13, T-243): lado en cm (siempre cuadrado),
 * posición en cm y aviso si es menor al mínimo recomendado para leerse.
 */
export function QrPropertiesPanel({
  placement,
  page,
  readOnly = false,
}: {
  placement: EditorPlacement;
  page: PageSizePt;
  readOnly?: boolean;
}) {
  const t = useTranslations("Editor");
  const updatePlacement = useTemplateEditorStore((state) => state.updatePlacement);

  function setSide(value: string) {
    const sideCm = Number(value);
    if (!Number.isFinite(sideCm) || sideCm <= 0) {
      return;
    }
    const size = qrBoxForSide(sideCm, page);
    updatePlacement(placement.key, {
      ...size,
      // Mantiene el QR dentro de la hoja al crecer (INV-03).
      x_ratio: Math.min(placement.x_ratio, Math.max(0, 1 - size.w_ratio)),
      y_ratio: Math.min(placement.y_ratio, Math.max(0, 1 - size.h_ratio)),
    });
  }

  function setPosition(axis: "x" | "y", value: string) {
    const cm = Number(value);
    if (!Number.isFinite(cm) || cm < 0) {
      return;
    }
    const sizePt = axis === "x" ? page.width : page.height;
    const span = axis === "x" ? placement.w_ratio : placement.h_ratio;
    const ratio = Math.min((cm * PT_PER_CM) / sizePt, Math.max(0, 1 - span));
    updatePlacement(placement.key, {
      [axis === "x" ? "x_ratio" : "y_ratio"]: Math.round(ratio * 100_000) / 100_000,
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("qrProps.title")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="space-y-1">
          <Label htmlFor="qr-side" className="text-xs text-muted-foreground">
            {t("qrProps.side")}
          </Label>
          <Input
            id="qr-side"
            type="number"
            min={0.5}
            step={0.1}
            value={qrSideCm(placement, page)}
            disabled={readOnly}
            onChange={(event) => setSide(event.target.value)}
          />
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1">
            <Label htmlFor="qr-x" className="text-xs text-muted-foreground">
              {t("qrProps.positionX")}
            </Label>
            <Input
              id="qr-x"
              type="number"
              min={0}
              step={0.1}
              value={toCm(placement.x_ratio, page.width)}
              disabled={readOnly}
              onChange={(event) => setPosition("x", event.target.value)}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="qr-y" className="text-xs text-muted-foreground">
              {t("qrProps.positionY")}
            </Label>
            <Input
              id="qr-y"
              type="number"
              min={0}
              step={0.1}
              value={toCm(placement.y_ratio, page.height)}
              disabled={readOnly}
              onChange={(event) => setPosition("y", event.target.value)}
            />
          </div>
        </div>
        {isQrTooSmall(placement, page) ? (
          <p role="status" className="text-xs text-amber-700">
            {t("qrProps.tooSmall", { min: MIN_QR_SIDE_CM })}
          </p>
        ) : null}
        <p className="text-xs text-muted-foreground">{t("qrProps.note")}</p>
      </CardContent>
    </Card>
  );
}
