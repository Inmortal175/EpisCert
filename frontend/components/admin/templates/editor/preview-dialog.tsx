"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { ErrorState } from "@/components/data/error-state";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApiErrorMessage } from "@/lib/api/hooks";
import {
  previewTemplateVersion,
  type FieldDefinition,
} from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

export function PreviewDialog({
  templateVersionId,
  fields,
}: {
  templateVersionId: string;
  fields: FieldDefinition[];
}) {
  const t = useTranslations("Editor");
  const dirty = useTemplateEditorStore((state) => state.dirty);
  const getErrorMessage = useApiErrorMessage();

  const [open, setOpen] = useState(false);
  const [values, setValues] = useState<Record<string, string>>({});
  const [objectUrl, setObjectUrl] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [objectUrl]);

  function handleOpenChange(next: boolean) {
    setOpen(next);
    if (!next && objectUrl) {
      URL.revokeObjectURL(objectUrl);
      setObjectUrl(null);
    }
  }

  async function generate() {
    setError(null);
    setIsLoading(true);
    try {
      const buffer = await previewTemplateVersion(templateVersionId, values);
      const blob = new Blob([buffer], { type: "application/pdf" });
      const nextUrl = URL.createObjectURL(blob);
      setObjectUrl((previous) => {
        if (previous) {
          URL.revokeObjectURL(previous);
        }
        return nextUrl;
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        <Button variant="outline">{t("preview")}</Button>
      </DialogTrigger>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>{t("previewTitle")}</DialogTitle>
          <DialogDescription>{t("previewDescription")}</DialogDescription>
        </DialogHeader>

        {dirty ? (
          <p role="alert" className="text-sm text-destructive">
            {t("previewSaveFirst")}
          </p>
        ) : null}

        <div className="grid gap-3 sm:grid-cols-2">
          {fields.map((field) => (
            <div key={field.id} className="space-y-1">
              <Label className="text-xs text-muted-foreground">
                {field.key}
              </Label>
              <Input
                value={values[field.key] ?? ""}
                onChange={(event) =>
                  setValues((previous) => ({
                    ...previous,
                    [field.key]: event.target.value,
                  }))
                }
              />
            </div>
          ))}
        </div>

        {error ? <ErrorState message={error} /> : null}

        {objectUrl ? (
          <iframe
            title={t("previewTitle")}
            src={objectUrl}
            className="h-96 w-full rounded border"
          />
        ) : null}

        <DialogFooter>
          <Button
            type="button"
            disabled={dirty || isLoading}
            onClick={generate}
          >
            {isLoading ? t("loadingPdf") : t("previewGenerate")}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
