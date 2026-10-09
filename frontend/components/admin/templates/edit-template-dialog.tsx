"use client";

import { useTranslations } from "next-intl";
import { Pencil } from "lucide-react";
import { useState, type FormEvent } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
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
import { useApiMutation } from "@/lib/api/hooks";
import { updateTemplate, type Template } from "@/lib/api/resources";

export function EditTemplateDialog({
  template,
  onUpdated,
}: {
  template: Template;
  onUpdated: () => void;
}) {
  const t = useTranslations("Templates");
  const [open, setOpen] = useState(false);
  const [name, setName] = useState(template.name);
  const [active, setActive] = useState(template.active);

  const update = useApiMutation((body: { name: string; active: boolean }) =>
    updateTemplate(template.id, body),
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      await update.mutate({ name, active });
      setOpen(false);
      onUpdated();
    } catch {
      // el error se muestra abajo
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm">
          <Pencil className="h-4 w-4" />
          {t("edit")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("editTitle")}</DialogTitle>
          <DialogDescription>{t("editDescription")}</DialogDescription>
        </DialogHeader>

        <form className="mt-4 space-y-4" onSubmit={handleSubmit} noValidate>
          <div className="space-y-2">
            <Label htmlFor={`template-name-${template.id}`}>
              {t("columns.name")}
            </Label>
            <Input
              id={`template-name-${template.id}`}
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <div className="flex items-center gap-2">
            <input
              id={`template-active-${template.id}`}
              type="checkbox"
              className="h-4 w-4 rounded border-input"
              checked={active}
              onChange={(event) => setActive(event.target.checked)}
            />
            <Label htmlFor={`template-active-${template.id}`}>
              {t("active")}
            </Label>
          </div>

          {update.error ? (
            <Alert variant="destructive">
              <AlertDescription>{update.error}</AlertDescription>
            </Alert>
          ) : null}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              {t("cancel")}
            </Button>
            <Button type="submit" disabled={update.isLoading}>
              {t("save")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
