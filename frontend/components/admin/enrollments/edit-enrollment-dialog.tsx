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
import { updateEnrollment, type Enrollment } from "@/lib/api/resources";

export function EditEnrollmentDialog({
  enrollment,
  onUpdated,
}: {
  enrollment: Enrollment;
  onUpdated: () => void;
}) {
  const t = useTranslations("Enrollments");
  const [open, setOpen] = useState(false);
  const [name, setName] = useState(enrollment.name);
  const [issueDate, setIssueDate] = useState(enrollment.issue_date ?? "");

  const locked = !["draft", "ready"].includes(enrollment.status);

  const update = useApiMutation((body: { name: string; issue_date: string | null }) =>
    updateEnrollment(enrollment.id, body),
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      await update.mutate({ name, issue_date: issueDate || null });
      setOpen(false);
      onUpdated();
    } catch {
      // el error se muestra abajo
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm">
          <Pencil className="mr-2 h-4 w-4" />
          {t("editEnrollment")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("editEnrollmentTitle")}</DialogTitle>
          <DialogDescription>{t("editEnrollmentDescription")}</DialogDescription>
        </DialogHeader>

        <form className="mt-4 space-y-4" onSubmit={handleSubmit} noValidate>
          <div className="space-y-2">
            <Label htmlFor="enrollment-name">{t("form.name")}</Label>
            <Input
              id="enrollment-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="enrollment-issue-date">{t("form.issueDate")}</Label>
            <Input
              id="enrollment-issue-date"
              type="date"
              value={issueDate}
              disabled={locked}
              onChange={(event) => setIssueDate(event.target.value)}
            />
            {locked ? (
              <p className="text-xs text-muted-foreground">
                {t("issueDateLocked")}
              </p>
            ) : null}
          </div>

          {update.error ? (
            <Alert variant="destructive">
              <AlertDescription>{update.error}</AlertDescription>
            </Alert>
          ) : null}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              {t("editForm.cancel")}
            </Button>
            <Button type="submit" disabled={update.isLoading}>
              {t("editForm.save")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
