"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { useTranslations } from "next-intl";
import { UserPlus } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LoadingState } from "@/components/data/loading-state";
import { ErrorState } from "@/components/data/error-state";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  addEnrollmentParticipant,
  listFieldDefinitions,
} from "@/lib/api/resources";

interface ParticipantFormProps {
  enrollmentId: string;
  certificateTypeId: string;
  onAdded?: () => void;
  /** Si es `false`, no envuelve en Card (para usar dentro de un modal). */
  showCard?: boolean;
}

const EMAIL_HINT = "email";

export function ParticipantForm({
  enrollmentId,
  certificateTypeId,
  onAdded,
  showCard = true,
}: ParticipantFormProps) {
  const t = useTranslations("Enrollments.participant");
  const fields = useApiQuery(`fields:${certificateTypeId}`, () =>
    listFieldDefinitions(certificateTypeId),
  );
  const add = useApiMutation(addEnrollmentParticipant);

  const [values, setValues] = useState<Record<string, string>>({});
  const [added, setAdded] = useState(false);

  useEffect(() => {
    const definitions = fields.data;
    if (!definitions) return;
    setValues((current) => {
      const next: Record<string, string> = { ...current };
      for (const field of definitions) {
        if (!(field.key in next)) next[field.key] = "";
      }
      return next;
    });
  }, [fields.data]);

  const update = (key: string, value: string) =>
    setValues((current) => ({ ...current, [key]: value }));

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setAdded(false);
    try {
      await add.mutate(enrollmentId, values);
      setAdded(true);
      setValues((current) =>
        Object.fromEntries(Object.keys(current).map((key) => [key, ""])),
      );
      onAdded?.();
    } catch {
      /* error mostrado vía add.error */
    }
  };

  if (fields.isLoading) return <LoadingState />;
  if (fields.error) {
    return <ErrorState message={fields.error} onRetry={fields.refetch} />;
  }

  const definitions = fields.data ?? [];

  if (definitions.length === 0) {
    const empty = (
      <Alert>
        <AlertDescription>
          {t("noFields")}{" "}
          <Link
            href="/admin/certificate-types"
            className="font-medium underline underline-offset-2"
          >
            {t("defineFields")}
          </Link>
        </AlertDescription>
      </Alert>
    );
    return showCard ? (
      <Card>
        <CardHeader>
          <CardTitle>{t("title")}</CardTitle>
        </CardHeader>
        <CardContent>{empty}</CardContent>
      </Card>
    ) : (
      empty
    );
  }

  const content = (
    <form
      className="max-h-[70vh] space-y-4 overflow-y-auto pr-1"
      onSubmit={handleSubmit}
      noValidate
    >
      {definitions.map((field) => {
        const isEmail =
          field.key === EMAIL_HINT || field.source_path === EMAIL_HINT;
        return (
          <div key={field.id} className="space-y-1">
            <Label htmlFor={`participant-${field.id}`}>
              {field.label || field.key}
              {field.required ? " *" : ""}
            </Label>
            <Input
              id={`participant-${field.id}`}
              type={isEmail ? "email" : "text"}
              value={values[field.key] ?? ""}
              onChange={(event) => update(field.key, event.target.value)}
            />
          </div>
        );
      })}

      {added ? (
        <Alert>
          <AlertDescription>{t("success")}</AlertDescription>
        </Alert>
      ) : null}
      {add.error ? (
        <Alert variant="destructive">
          <AlertDescription>{add.error}</AlertDescription>
        </Alert>
      ) : null}

      <Button type="submit" disabled={add.isLoading}>
        <UserPlus className="mr-2 h-4 w-4" />
        {add.isLoading ? t("submitting") : t("submit")}
      </Button>
    </form>
  );

  if (!showCard) {
    return content;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("title")}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="mb-4 text-sm text-muted-foreground">{t("description")}</p>
        {content}
      </CardContent>
    </Card>
  );
}
