"use client";

import { useState, useEffect } from "react";
import { useTranslations } from "next-intl";

import { uploadAsset } from "@/lib/api/resources/assets";
import { apiBaseUrl } from "@/lib/config";
import {
  getThemeSettings,
  updateThemeSettings,
} from "@/lib/api/resources/theme";
import { getForegroundColor } from "@/lib/theme/contrast";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert, AlertDescription } from "@/components/ui/alert";

const HEX_REGEX = /^#[0-9A-Fa-f]{6}$/;

export function BrandingSettingsForm() {
  const t = useTranslations("AdminSettingsBranding");
  const [colorInput, setColorInput] = useState<string>("#2563eb");
  const [colorError, setColorError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [logoUrl, setLogoUrl] = useState<string>(`${apiBaseUrl()}/public/theme-settings/logo`);
  const [logoIsDefault, setLogoIsDefault] = useState(true);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [logoBusy, setLogoBusy] = useState(false);
  const [logoError, setLogoError] = useState<string | null>(null);
  const [logoMessage, setLogoMessage] = useState<string | null>(null);

  // Cargar la configuración actual
  useEffect(() => {
    const loadSettings = async () => {
      try {
        const settings = await getThemeSettings();
        if (settings?.primary_color) {
          setColorInput(settings.primary_color);
        }
        if (settings) {
          setLogoUrl(settings.logo_url);
          setLogoIsDefault(settings.logo_is_default ?? true);
        }
      } catch {
        // Fallback al valor por defecto
      } finally {
        setIsLoading(false);
      }
    };
    loadSettings();
  }, []);

  const handleColorChange = (value: string) => {
    setColorInput(value);
    setColorError(null);
    setSaveError(null);
    setSaveSuccess(false);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setColorError(null);
    setSaveError(null);
    setSaveSuccess(false);

    if (!HEX_REGEX.test(colorInput)) {
      setColorError(t("color_description"));
      return;
    }

    try {
      setIsSaving(true);
      await updateThemeSettings({
        primary_color: colorInput,
      });
      setSaveSuccess(true);
    } catch (_err) {
      setSaveError(t("save_error"));
    } finally {
      setIsSaving(false);
    }
  };

  const handleLogoUpload = async () => {
    setLogoError(null);
    setLogoMessage(null);
    if (!logoFile) {
      setLogoError(t("logo_no_file"));
      return;
    }
    try {
      setLogoBusy(true);
      const asset = await uploadAsset("logo", logoFile);
      const updated = await updateThemeSettings({ logo_asset_id: asset.id });
      setLogoUrl(`${updated.logo_url}?v=${Date.now()}`);
      setLogoIsDefault(false);
      setLogoFile(null);
      setLogoMessage(t("logo_uploaded"));
      window.dispatchEvent(new Event("theme:changed"));
    } catch (_err) {
      setLogoError(t("logo_error"));
    } finally {
      setLogoBusy(false);
    }
  };

  const handleLogoReset = async () => {
    setLogoError(null);
    setLogoMessage(null);
    try {
      setLogoBusy(true);
      const updated = await updateThemeSettings({ logo_asset_id: null });
      setLogoUrl(`${updated.logo_url}?v=${Date.now()}`);
      setLogoIsDefault(true);
      setLogoMessage(t("logo_reset_done"));
      window.dispatchEvent(new Event("theme:changed"));
    } catch (_err) {
      setLogoError(t("logo_error"));
    } finally {
      setLogoBusy(false);
    }
  };

  const foregroundColor = HEX_REGEX.test(colorInput)
    ? getForegroundColor(colorInput)
    : "#000000";

  return (
    <div className="space-y-6">
      {/* Alert de éxito */}
      {saveSuccess && (
        <Alert className="border-green-200 bg-green-50">
          <AlertDescription className="text-green-800">
            {t("saved_successfully")}
          </AlertDescription>
        </Alert>
      )}

      {/* Alert de error */}
      {saveError && (
        <Alert className="border-red-200 bg-red-50">
          <AlertDescription className="text-red-800">
            {saveError}
          </AlertDescription>
        </Alert>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Color primario */}
        <div className="space-y-2">
          <Label htmlFor="primary-color">{t("primary_color_label")}</Label>
          <div className="flex gap-4">
            <Input
              id="primary-color"
              type="text"
              placeholder="#2563eb"
              value={colorInput}
              onChange={(e) => handleColorChange(e.target.value)}
              className="max-w-xs font-mono"
              disabled={isLoading}
            />
            {/* Input de color nativo para picker visual */}
            <input
              type="color"
              value={colorInput}
              onChange={(e) => handleColorChange(e.target.value)}
              className="h-10 w-16 cursor-pointer rounded border"
              disabled={isLoading}
            />
          </div>
          <p className="text-sm text-muted-foreground">{t("color_description")}</p>
          {colorError && (
            <p className="text-sm text-red-600">{colorError}</p>
          )}
        </div>

        {/* Preview del color */}
        <div className="space-y-2">
          <p className="text-sm font-medium">{t("color_preview")}</p>
          <div
            style={{
              backgroundColor: colorInput,
              color: foregroundColor,
            }}
            className="rounded p-4 text-center text-sm font-medium transition-colors"
          >
            {t("preview_text")}
          </div>
        </div>

        {/* Logo: carga, reemplazo y logo por defecto siempre disponible (RF-24). */}
        <div className="space-y-3">
          <Label htmlFor="logo-file">{t("logo_label")}</Label>
          <p className="text-sm text-muted-foreground">{t("logo_description")}</p>
          <p className="text-sm font-medium" data-testid="logo-badge">
            {logoIsDefault ? t("logo_default_badge") : t("logo_custom_badge")}
          </p>
          <img src={logoUrl} alt={t("logo_label")} className="h-12 w-auto" />
          <div className="flex flex-wrap items-center gap-3">
            <Input
              id="logo-file"
              type="file"
              accept="image/png,image/jpeg,image/gif,image/webp"
              onChange={(e) => setLogoFile(e.target.files?.[0] ?? null)}
              disabled={logoBusy}
              className="max-w-xs"
            />
            <Button type="button" onClick={handleLogoUpload} disabled={logoBusy || !logoFile}>
              {t("logo_upload")}
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={handleLogoReset}
              disabled={logoBusy || logoIsDefault}
            >
              {t("logo_reset")}
            </Button>
          </div>
          {logoError && <p className="text-sm text-red-600" role="alert">{logoError}</p>}
          {logoMessage && <p className="text-sm text-emerald-700" role="status">{logoMessage}</p>}
        </div>

        {/* Botón de guardar */}
        <Button
          type="submit"
          disabled={isLoading || isSaving}
        >
          {isSaving ? t("saving") : t("save_button")}
        </Button>
      </form>
    </div>
  );
}
