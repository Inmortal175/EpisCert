"use client";

import { useParams, useRouter } from "next/navigation";
import { useTranslations } from "next-intl";

import { CertificateTypeForm, type CertificateTypeFormSubmit } from "@/components/admin/certificate-types/certificate-type-form";
import { PageHeader } from "@/components/admin/page-header";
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

  return (
    <div className="space-y-6">
      <PageHeader title={t("editTitle")} description={t("editDescription")} />
      <CertificateTypeForm
        initialValues={{
          code: certificateType.code,
          name: certificateType.name,
          description: certificateType.description ?? "",
          active: certificateType.active,
        }}
        onSubmit={handleSubmit}
        isSubmitting={update.isLoading}
        serverError={update.error}
        submitLabel={t("save")}
      />
    </div>
  );
}
