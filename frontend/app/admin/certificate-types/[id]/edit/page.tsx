"use client";

import { useParams, useRouter } from "next/navigation";
import { useTranslations } from "next-intl";

import { CertificateTypeForm, type CertificateTypeFormSubmit } from "@/components/admin/certificate-types/certificate-type-form";
import { FieldsManager } from "@/components/admin/certificate-types/fields-manager";
import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  retrieveCertificateType,
  updateCertificateType,
} from "@/lib/api/resources";

export default function EditCertificateTypePage() {
  const t = useTranslations("CertificateTypes");
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const id = params.id;

  const query = useApiQuery(`certificate-type:${id}`, () =>
    retrieveCertificateType(id),
  );
  const update = useApiMutation((values: CertificateTypeFormSubmit) =>
    updateCertificateType(id, values),
  );

  async function handleSubmit(values: CertificateTypeFormSubmit) {
    try {
      await update.mutate(values);
      router.push("/admin/certificate-types");
    } catch {
      // el error se muestra vía update.error
    }
  }

  if (query.isLoading) {
    return <LoadingState />;
  }
  if (query.error || !query.data) {
    return (
      <ErrorState message={query.error ?? undefined} onRetry={query.refetch} />
    );
  }

  const certificateType = query.data;

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title"), href: "/admin/certificate-types" },
    { label: certificateType.name },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("editTitle")}
        description={t("editDescription")}
        breadcrumbs={breadcrumbs}
        onBack={() => router.back()}
      />
      <p className="text-sm text-muted-foreground">
        {t("form.code")}: <span className="font-mono">{certificateType.code}</span>
      </p>
      <CertificateTypeForm
        initialValues={{
          name: certificateType.name,
          description: certificateType.description ?? "",
          active: certificateType.active,
        }}
        onSubmit={handleSubmit}
        isSubmitting={update.isLoading}
        serverError={update.error}
        submitLabel={t("save")}
      />
      <FieldsManager certificateTypeId={id} />
    </div>
  );
}
