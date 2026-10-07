"use client";

import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { Plus } from "lucide-react";
import { useState, type FormEvent } from "react";

import { UploadPdfField } from "@/components/admin/templates/upload-pdf-field";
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
import { Label } from "@/components/ui/label";
import { useApiMutation } from "@/lib/api/hooks";
import { createTemplateVersion } from "@/lib/api/resources";

export function NewVersionDialog({ templateId }: { templateId: string }) {
  const t = useTranslations("Templates");
  const tCommon = useTranslations("Common");
  const router = useRouter();

  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [presigned, setPresigned] = useState(false);

  const create = useApiMutation((candidate: File) =>
    createTemplateVersion(templateId, candidate, presigned),
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setFileError(t("upload.required"));
      return;
    }
    setFileError(null);
    try {
      const version = await create.mutate(file);
      setOpen(false);
      router.push(`/admin/templates/${templateId}/versions/${version.id}`);
    } catch {
      // el error se muestra vía create.error
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          {t("newVersion")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("newVersion")}</DialogTitle>
          <DialogDescription>{t("versionsDescription")}</DialogDescription>
        </DialogHeader>

        <form className="mt-4 space-y-4" onSubmit={handleSubmit} noValidate>
          <UploadPdfField
            file={file}
            onFileChange={setFile}
            error={fileError}
          />

          <div className="flex items-center gap-2">
            <input
              id="pdf-presigned"
              type="checkbox"
              className="h-4 w-4 rounded border-input"
              checked={presigned}
              onChange={(event) => setPresigned(event.target.checked)}
            />
            <Label htmlFor="pdf-presigned">{t("presigned")}</Label>
          </div>

          {create.error ? <ErrorState message={create.error} /> : null}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
            >
              {tCommon("cancel")}
            </Button>
            <Button type="submit" disabled={create.isLoading}>
              {create.isLoading ? tCommon("loading") : t("createVersion")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
