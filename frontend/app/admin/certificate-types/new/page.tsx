"use client";

import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";

import { CertificateTypeForm } from "@/components/admin/certificate-types/certificate-type-form";
import { PageHeader } from "@/components/admin/page-header";
import { useApiMutation } from "@/lib/api/hooks";
import { createCertificateType } from "@/lib/api/resources";

export default function NewCertificateTypePage() {
  const t = useTranslations("CertificateTypes");
  const router = useRouter();
  const create = useApiMutation(createCertificateType);

  async function handleSubmit(values: Parameters<typeof create.mutate>[0]) {
    try {
      await create.mutate(values);
      router.push("/admin/certificate-types");
    } catch {
      // el error se muestra vía create.error
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title={t("newTitle")} description={t("newDescription")} />
      <CertificateTypeForm
        initialValues={{ code: "", name: "", description: "", active: true }}
        onSubmit={handleSubmit}
        isSubmitting={create.isLoading}
        serverError={create.error}
        submitLabel={t("create")}
      />
    </div>
  );
}
