"use client";

import { useParams, useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { CheckCircle2, Plus } from "lucide-react";

import { FieldsManager } from "@/components/admin/certificate-types/fields-manager";
import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useApiQuery } from "@/lib/api/hooks";
import { retrieveCertificateType } from "@/lib/api/resources";

export default function ConfigureFieldsPage() {
  const t = useTranslations("CertificateTypes");
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const id = params.id;

  const query = useApiQuery(`certificate-type:${id}`, () =>
    retrieveCertificateType(id),
  );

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
    { label: t("new") },
    { label: "Configurar campos" },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("configureFieldsTitle") || "Configurar campos"}
        description={t("configureFieldsDescription") || "Agrega los campos que tendrá el certificado"}
        breadcrumbs={breadcrumbs}
        onBack={() => router.back()}
      />

      {/* Resumen del tipo de certificado creado */}
      <Card className="bg-green-50 border-green-200 dark:bg-green-950 dark:border-green-800">
        <CardHeader>
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-5 w-5 text-green-600 dark:text-green-400" />
            <CardTitle className="text-green-900 dark:text-green-100">
              {t("created") || "Tipo de certificado creado"}
            </CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-2">
          <div>
            <p className="text-sm text-green-700 dark:text-green-300">
              <strong>{t("form.code")}:</strong>{" "}
              <span className="font-mono">{certificateType.code}</span>
            </p>
            <p className="text-sm text-green-700 dark:text-green-300">
              <strong>{t("form.name")}:</strong> {certificateType.name}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Gestor de campos */}
      <div>
        <h2 className="text-lg font-semibold mb-4">{t("form.fields") || "Campos del certificado"}</h2>
        <FieldsManager certificateTypeId={id} />
      </div>

      {/* Acciones */}
      <div className="flex gap-2">
        <Button
          onClick={() => router.push("/admin/certificate-types")}
        >
          Completado
        </Button>
        <Button
          variant="outline"
          onClick={() => router.push(`/admin/certificate-types/${id}/edit`)}
        >
          Editar tipo de certificado
        </Button>
      </div>
    </div>
  );
}
