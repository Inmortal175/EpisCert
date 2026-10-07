"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { useState, type FormEvent } from "react";

import { ErrorState } from "@/components/data/error-state";
import { FormField } from "@/components/forms/form-field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  certificateTypeSchema,
  mapZodIssues,
  type CertificateTypeFormValues,
} from "@/lib/validation";

type FormFieldName = keyof CertificateTypeFormValues;

export interface CertificateTypeFormSubmit {
  code: string;
  name: string;
  description?: string;
  active: boolean;
}

export function CertificateTypeForm({
  initialValues,
  onSubmit,
  isSubmitting,
  serverError,
  submitLabel,
}: {
  initialValues: CertificateTypeFormValues;
  onSubmit: (values: CertificateTypeFormSubmit) => Promise<void>;
  isSubmitting: boolean;
  serverError: string | null;
  submitLabel: string;
}) {
  const t = useTranslations("CertificateTypes");
  const tCommon = useTranslations("Common");
  const tValidation = useTranslations("Validation");

  const [values, setValues] = useState<CertificateTypeFormValues>(initialValues);
  const [errors, setErrors] = useState<
    Partial<Record<FormFieldName, string>>
  >({});

  function update<K extends FormFieldName>(
    field: K,
    value: CertificateTypeFormValues[K],
  ) {
    setValues((previous) => ({ ...previous, [field]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsed = certificateTypeSchema.safeParse(values);
    if (!parsed.success) {
      setErrors(mapZodIssues<FormFieldName>(parsed.error, tValidation));
      return;
    }
    setErrors({});
    await onSubmit({
      ...parsed.data,
      description: parsed.data.description || undefined,
    });
  }

  return (
    <form className="max-w-md space-y-4" onSubmit={handleSubmit} noValidate>
      <FormField id="code" label={t("form.code")} error={errors.code}>
        <Input
          id="code"
          value={values.code}
          autoComplete="off"
          onChange={(event) => update("code", event.target.value)}
        />
      </FormField>

      <FormField id="name" label={t("form.name")} error={errors.name}>
        <Input
          id="name"
          value={values.name}
          autoComplete="off"
          onChange={(event) => update("name", event.target.value)}
        />
      </FormField>

      <FormField
        id="description"
        label={t("form.description")}
        error={errors.description}
      >
        <Input
          id="description"
          value={values.description ?? ""}
          autoComplete="off"
          onChange={(event) => update("description", event.target.value)}
        />
      </FormField>

      <div className="flex items-center gap-2">
        <input
          id="active"
          type="checkbox"
          className="h-4 w-4 rounded border-input"
          checked={values.active}
          onChange={(event) => update("active", event.target.checked)}
        />
        <Label htmlFor="active">{t("form.active")}</Label>
      </div>

      {serverError ? <ErrorState message={serverError} /> : null}

      <div className="flex gap-2">
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? tCommon("loading") : submitLabel}
        </Button>
        <Button type="button" variant="outline" asChild>
          <Link href="/admin/certificate-types">{tCommon("cancel")}</Link>
        </Button>
      </div>
    </form>
  );
}
