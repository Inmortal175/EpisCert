"use client";

import { useTranslations } from "next-intl";
import { Plus, QrCode, Upload } from "lucide-react";
import { useRef, useState, type ChangeEvent } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { IconButton } from "@/components/ui/icon-button";
import { Input } from "@/components/ui/input";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  assetContentUrl,
  ensureQrAsset,
  listAssets,
  uploadAsset,
  type Asset,
  type AssetKind,
  type AssetReadKind,
} from "@/lib/api/resources";
import { DEFAULT_QR_SIDE_CM, qrBoxForSide } from "@/lib/editor/placement-kinds";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

const KINDS: AssetKind[] = ["signature", "seal", "logo"];
/** Página por defecto (A4 en puntos) si el PDF aún no cargó su tamaño. */
const A4_PT = { width: 595, height: 842 };

const KIND_LABEL_KEY: Record<AssetReadKind, string> = {
  signature: "kindSignature",
  seal: "kindSeal",
  logo: "kindLogo",
  qr: "kindQr",
};

export function AssetPalette({ readOnly = false }: { readOnly?: boolean }) {
  const t = useTranslations("Editor");
  const assets = useApiQuery("assets:all", () => listAssets());
  const upload = useApiMutation(uploadAsset);
  const ensureQr = useApiMutation(ensureQrAsset);
  const addPlacement = useTemplateEditorStore((state) => state.addPlacement);
  const placements = useTemplateEditorStore((state) => state.placements);
  const select = useTemplateEditorStore((state) => state.select);
  const page = useTemplateEditorStore((state) => state.page);
  const pdfSize = useTemplateEditorStore((state) => state.pdfSize);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [kind, setKind] = useState<AssetKind>("signature");
  // El QR se gestiona con el botón dedicado (asset singleton); no se lista
  // como recurso normal para no duplicarlo ni mostrar assets sin archivo.
  const availableAssets = (assets.data ?? []).filter(
    (asset) => asset.kind !== "qr",
  );

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      await upload.mutate(kind, file);
      assets.refetch();
    } finally {
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  function addAsset(asset: Asset) {
    addPlacement({
      kind: "image",
      page,
      x_ratio: 0.7,
      y_ratio: 0.75,
      w_ratio: 0.2,
      h_ratio: 0.12,
      z_index: 0,
      asset_id: asset.id,
      only_if_presigned_false: false,
    });
  }

  async function addQr() {
    try {
      const asset = await ensureQr.mutate();
      const existing = placements.find(
        (item) => item.kind === "qr" || item.asset_id === asset.id,
      );
      if (existing) {
        select(existing.key);
        return;
      }
      // RN-06.13: el QR es un tipo propio y siempre cuadrado en puntos del PDF.
      const size = qrBoxForSide(DEFAULT_QR_SIDE_CM, pdfSize ?? A4_PT);
      addPlacement({
        kind: "qr",
        page,
        x_ratio: Math.max(0, 0.9 - size.w_ratio),
        y_ratio: Math.max(0, 0.9 - size.h_ratio),
        ...size,
        z_index: 0,
        asset_id: asset.id,
        only_if_presigned_false: false,
      });
    } catch {
      /* error mostrado vía ensureQr.error */
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("assetsTitle")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-end gap-2">
          <div className="flex-1 space-y-1">
            <label
              htmlFor="asset-kind"
              className="text-xs text-muted-foreground"
            >
              {t("assetKind")}
            </label>
            <select
              id="asset-kind"
              className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm"
              value={kind}
              onChange={(event) => setKind(event.target.value as AssetKind)}
              disabled={readOnly}
            >
              {KINDS.map((value) => (
                <option key={value} value={value}>
                  {t(KIND_LABEL_KEY[value])}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <span className="block text-xs text-muted-foreground">
              {t("uploadAsset")}
            </span>
            <IconButton
              label={t("uploadAsset")}
              variant="outline"
              size="sm"
              disabled={readOnly || upload.isLoading}
              onClick={() => fileRef.current?.click()}
            >
              <Upload className="h-4 w-4" />
            </IconButton>
            <Input
              ref={fileRef}
              type="file"
              accept="image/png,image/jpeg,image/gif,image/webp"
              className="hidden"
              onChange={handleUpload}
            />
          </div>
        </div>

        {upload.error ? (
          <Alert variant="destructive">
            <AlertDescription>{upload.error}</AlertDescription>
          </Alert>
        ) : null}

        <Button
          type="button"
          variant="secondary"
          size="sm"
          className="w-full"
          disabled={readOnly || ensureQr.isLoading}
          onClick={addQr}
        >
          <QrCode className="mr-2 h-4 w-4" />
          {t("addQr")}
        </Button>
        {ensureQr.error ? (
          <Alert variant="destructive">
            <AlertDescription>{ensureQr.error}</AlertDescription>
          </Alert>
        ) : null}

        {availableAssets.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("assetsEmpty")}</p>
        ) : (
          <ul className="space-y-2">
            {availableAssets.map((asset) => (
              <li
                key={asset.id}
                className="flex items-center justify-between gap-2"
              >
                <span className="flex items-center gap-2 truncate text-sm">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={assetContentUrl(asset.id)}
                    alt=""
                    className="h-8 w-8 rounded border object-contain"
                  />
                  {t(KIND_LABEL_KEY[asset.kind])}
                </span>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={readOnly}
                  onClick={() => addAsset(asset)}
                >
                  <Plus className="h-4 w-4" />
                  {t("addAsset")}
                </Button>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
