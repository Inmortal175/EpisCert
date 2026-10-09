"use client";

import { useTranslations } from "next-intl";
import { Pencil } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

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
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  listFieldDefinitions,
  updatePerson,
  updatePersonEnrollmentRowData,
  type PersonEnrollment,
} from "@/lib/api/resources";

export function EditParticipantDialog({
  enrollmentId,
  certificateTypeId,
  personEnrollment,
  onUpdated,
}: {
  enrollmentId: string;
  certificateTypeId: string;
  personEnrollment: PersonEnrollment;
  onUpdated: () => void;
}) {
  const t = useTranslations("Enrollments");
  const fields = useApiQuery(`fields:${certificateTypeId}`, () =>
    listFieldDefinitions(certificateTypeId),
  );
  const [open, setOpen] = useState(false);
  const [fullName, setFullName] = useState(personEnrollment.full_name ?? "");
  const [dni, setDni] = useState(personEnrollment.dni ?? "");
  const [email, setEmail] = useState(personEnrollment.email ?? "");
  const [rowData, setRowData] = useState<Record<string, string>>({});

  const updatePersonMutation = useApiMutation(
    (body: { full_name: string; dni: string; email: string }) =>
      updatePerson(personEnrollment.person_id as string, body),
  );
  const updateRowData = useApiMutation((values: Record<string, unknown>) =>
    updatePersonEnrollmentRowData(enrollmentId, personEnrollment.id, values),
  );

  const nonPersonFields = (fields.data ?? []).filter(
    (field) => field.source !== "person",
  );

  useEffect(() => {
    const source = (personEnrollment.row_data ?? {}) as Record<string, unknown>;
    setRowData(
      Object.fromEntries(
        nonPersonFields.map((field) => [field.key, String(source[field.key] ?? "")]),
      ),
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fields.data, personEnrollment.id]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      if (personEnrollment.person_id) {
        await updatePersonMutation.mutate({ full_name: fullName, dni, email });
      }
      if (nonPersonFields.length > 0) {
        await updateRowData.mutate(rowData);
      }
      setOpen(false);
      onUpdated();
    } catch {
      // el error se muestra abajo
    }
  }

  const error = updatePersonMutation.error ?? updateRowData.error;
  const isLoading = updatePersonMutation.isLoading || updateRowData.isLoading;

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm" disabled={!personEnrollment.person_id}>
          <Pencil className="h-4 w-4" />
          {t("actions.editParticipant")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("editParticipantTitle")}</DialogTitle>
          <DialogDescription>{t("editParticipantDescription")}</DialogDescription>
        </DialogHeader>

        <form
          className="mt-4 max-h-[70vh] space-y-4 overflow-y-auto pr-1"
          onSubmit={handleSubmit}
          noValidate
        >
          <div className="space-y-2">
            <Label htmlFor={`full-name-${personEnrollment.id}`}>
              {t("editForm.fullName")}
            </Label>
            <Input
              id={`full-name-${personEnrollment.id}`}
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor={`dni-${personEnrollment.id}`}>
              {t("editForm.dni")}
            </Label>
            <Input
              id={`dni-${personEnrollment.id}`}
              inputMode="numeric"
              value={dni}
              onChange={(event) => setDni(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor={`email-${personEnrollment.id}`}>
              {t("editForm.email")}
            </Label>
            <Input
              id={`email-${personEnrollment.id}`}
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </div>

          {nonPersonFields.map((field) => (
            <div key={field.id} className="space-y-2">
              <Label htmlFor={`row-${field.id}`}>
                {field.label || field.key}
              </Label>
              <Input
                id={`row-${field.id}`}
                value={rowData[field.key] ?? ""}
                onChange={(event) =>
                  setRowData((current) => ({
                    ...current,
                    [field.key]: event.target.value,
                  }))
                }
              />
            </div>
          ))}

          {error ? (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          ) : null}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              {t("editForm.cancel")}
            </Button>
            <Button type="submit" disabled={isLoading}>
              {t("editForm.save")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
