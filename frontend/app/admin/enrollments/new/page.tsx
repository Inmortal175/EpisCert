"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { useState, type FormEvent } from "react";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { ErrorState } from "@/components/data/error-state";
import { FormField } from "@/components/forms/form-field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import { createEnrollment, listCertificateTypes } from "@/lib/api/resources";
import {
  enrollmentSchema,
  mapZodIssues,
  type EnrollmentFormValues,
} from "@/lib/validation";

type FieldName = keyof EnrollmentFormValues;

export default function NewEnrollmentPage() {
  const t = useTranslations("Enrollments");
  const tCommon = useTranslations("Common");
  const tValidation = useTranslations("Validation");
  const router = useRouter();

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title"), href: "/admin/enrollments" },
    { label: t("newTitle") },
  ];

  const types = useApiQuery("certificate-types:options", () =>
    listCertificateTypes({ pageSize: 100 }),
  );
  const create = useApiMutation(createEnrollment);

  const [name, setName] = useState("");
  const [certificateTypeId, setCertificateTypeId] = useState("");
  const [issueDate, setIssueDate] = useState("");
  const [errors, setErrors] = useState<Partial<Record<FieldName, string>>>({});

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsed = enrollmentSchema.safeParse({
      certificate_type_id: certificateTypeId,
      name,
      issue_date: issueDate || undefined,
    });
    if (!parsed.success) {
      setErrors(mapZodIssues<FieldName>(parsed.error, tValidation));
      return;
    }
    setErrors({});
    try {
      const enrollment = await create.mutate({
        certificate_type_id: parsed.data.certificate_type_id,
        name: parsed.data.name,
        issue_date: parsed.data.issue_date || undefined,
      });
      router.push(`/admin/enrollments/${enrollment.id}`);
    } catch {
      // el error se muestra vía create.error
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title={t("newTitle")} description={t("newDescription")} breadcrumbs={breadcrumbs} />

      <form className="max-w-md space-y-4" onSubmit={handleSubmit} noValidate>
        <FormField id="name" label={t("form.name")} error={errors.name}>
          <Input
            id="name"
            value={name}
            autoComplete="off"
            onChange={(event) => setName(event.target.value)}
          />
        </FormField>

        <FormField
          id="certificate-type"
          label={t("form.type")}
          error={errors.certificate_type_id}
        >
          <Select value={certificateTypeId} onValueChange={setCertificateTypeId}>
            <SelectTrigger id="certificate-type" className="w-full">
              <SelectValue placeholder={t("selectType")} />
            </SelectTrigger>
            <SelectContent>
              {(types.data?.results ?? []).map((type) => (
                <SelectItem key={type.id} value={type.id}>
                  {type.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </FormField>

        <FormField
          id="issue-date"
          label={t("form.issueDate")}
          error={errors.issue_date}
        >
          <Input
            id="issue-date"
            type="date"
            value={issueDate}
            onChange={(event) => setIssueDate(event.target.value)}
          />
        </FormField>

        {create.error ? <ErrorState message={create.error} /> : null}

        <div className="flex gap-2">
          <Button type="submit" disabled={create.isLoading}>
            {create.isLoading ? tCommon("loading") : t("create")}
          </Button>
          <Button type="button" variant="outline" asChild>
            <Link href="/admin/enrollments">{tCommon("cancel")}</Link>
          </Button>
        </div>
      </form>
    </div>
  );
}
