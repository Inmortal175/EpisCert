"use client";

import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";

import { CertificateTypeForm } from "@/components/admin/certificate-types/certificate-type-form";
import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { useApiMutation } from "@/lib/api/hooks";
import { createCertificateType } from "@/lib/api/resources";

export default function NewCertificateTypePage() {
  const t = useTranslations("CertificateTypes");
  const router = useRouter();
  const create = useApiMutation(createCertificateType);

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: t("title"), href: "/admin/certificate-types" },
    { label: t("new") },
  ];

  async function handleSubmit(values: Parameters<typeof create.mutate>[0]) {
    try {
      const result = await create.mutate(values);
      // Redirigir a la página de configuración de campos después de crear
      router.push(`/admin/certificate-types/${result.id}/configure-fields`);
    } catch {
      // el error se muestra vía create.error
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("newTitle")}
        description={t("newDescription")}
        breadcrumbs={breadcrumbs}
        onBack={() => router.back()}
      />
      <CertificateTypeForm
        initialValues={{ name: "", description: "", active: true }}
        onSubmit={handleSubmit}
        isSubmitting={create.isLoading}
        serverError={create.error}
        submitLabel={t("create")}
      />
    </div>
  );
}
