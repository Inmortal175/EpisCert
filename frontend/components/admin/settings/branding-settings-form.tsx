"use client";

import { useCallback, useState } from "react";
import { useTranslations } from "next-intl";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useMutation, useQuery } from "@tanstack/react-query";

import {
  getThemeSettings,
  updateThemeSettings,
  ThemeSettingsWrite,
} from "@/lib/api/resources/theme";
import { getForegroundColor } from "@/lib/theme/contrast";
import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Alert, AlertDescription } from "@/components/ui/alert";

const BrandingSettingsSchema = z.object({
  primary_color: z
    .string()
    .regex(/^#[0-9A-Fa-f]{6}$/, "El color debe ser un código hex válido (#RRGGBB)"),
});

type BrandingSettingsFormValues = z.infer<typeof BrandingSettingsSchema>;

export function BrandingSettingsForm() {
  const t = useTranslations("admin.settings.branding");
  const [previewColor, setPreviewColor] = useState<string>("#2563eb");

  // Fetchear la configuración actual
  const { data: themeSettings, isLoading: isLoadingSettings } = useQuery({
    queryKey: ["theme-settings"],
    queryFn: () => getThemeSettings(),
  });

  // Inicializar formulario
  const form = useForm<BrandingSettingsFormValues>({
    resolver: zodResolver(BrandingSettingsSchema),
    defaultValues: {
      primary_color: themeSettings?.primary_color || "#2563eb",
    },
    values: {
      primary_color: themeSettings?.primary_color || "#2563eb",
    },
  });

  // Mutación para guardar
  const updateMutation = useMutation({
    mutationFn: (data: ThemeSettingsWrite) => updateThemeSettings(data),
    onSuccess: (result) => {
      // Revalidar query después de actualizar
      setPreviewColor(result.primary_color);
    },
  });

  const onSubmit = useCallback(
    async (values: BrandingSettingsFormValues) => {
      try {
        await updateMutation.mutateAsync({
          primary_color: values.primary_color,
        });
      } catch (_err) {
        // El hook de error del form lo maneja
      }
    },
    [updateMutation]
  );

  const currentColor = form.watch("primary_color");
  const foregroundColor = getForegroundColor(currentColor);

  return (
    <div className="space-y-6">
      {/* Alert de éxito */}
      {updateMutation.isSuccess && (
        <Alert className="border-green-200 bg-green-50">
          <AlertDescription className="text-green-800">
            {t("saved_successfully")}
          </AlertDescription>
        </Alert>
      )}

      {/* Alert de error */}
      {updateMutation.isError && (
        <Alert className="border-red-200 bg-red-50">
          <AlertDescription className="text-red-800">
            {t("save_error")}
          </AlertDescription>
        </Alert>
      )}

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
          {/* Color primario */}
          <FormField
            control={form.control}
            name="primary_color"
            render={({ field }) => (
              <FormItem>
                <FormLabel>{t("primary_color_label")}</FormLabel>
                <FormControl>
                  <div className="flex gap-4">
                    <Input
                      {...field}
                      type="text"
                      placeholder="#2563eb"
                      className="max-w-xs font-mono"
                      onChange={(e) => {
                        field.onChange(e);
                        setPreviewColor(e.target.value);
                      }}
                    />
                    {/* Input de color nativo para picker visual */}
                    <input
                      type="color"
                      value={currentColor}
                      onChange={(e) => {
                        field.onChange(e.target.value);
                        setPreviewColor(e.target.value);
                      }}
                      className="h-10 w-16 cursor-pointer rounded border"
                    />
                  </div>
                </FormControl>
                <FormDescription>{t("color_description")}</FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />

          {/* Preview del color */}
          <div className="space-y-2">
            <p className="text-sm font-medium">{t("color_preview")}</p>
            <div
              style={{
                backgroundColor: currentColor,
                color: foregroundColor,
              }}
              className="rounded p-4 text-center text-sm font-medium transition-colors"
            >
              {t("preview_text")}
            </div>
          </div>

          {/* Nota sobre logo (placeholder para iteración futura) */}
          <div className="rounded bg-blue-50 p-4">
            <p className="text-sm text-blue-900">
              {t("logo_coming_soon")}
            </p>
          </div>

          {/* Botón de guardar */}
          <Button
            type="submit"
            disabled={isLoadingSettings || updateMutation.isPending}
          >
            {updateMutation.isPending ? t("saving") : t("save_button")}
          </Button>
        </form>
      </Form>
    </div>
  );
}
