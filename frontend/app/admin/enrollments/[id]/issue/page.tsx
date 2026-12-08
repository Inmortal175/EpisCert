"use client";

import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";

import { PageHeader, type Breadcrumb } from "@/components/admin/page-header";
import { IssuePanel } from "@/components/admin/enrollments/issue-panel";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { useApiQuery } from "@/lib/api/hooks";
import { retrieveEnrollment } from "@/lib/api/resources";

export default function EnrollmentIssuePage() {
  const t = useTranslations("Enrollments.issue");
  const tEnrollments = useTranslations("Enrollments");
  const params = useParams<{ id: string }>();
  const id = params.id;
  const enrollment = useApiQuery(`enrollment:${id}`, () =>
    retrieveEnrollment(id),
  );

  const breadcrumbs: Breadcrumb[] = [
    { label: "Administración", href: "/admin" },
    { label: tEnrollments("title"), href: "/admin/enrollments" },
    { label: enrollment.data?.name ?? "Cargando...", href: `/admin/enrollments/${id}` },
    { label: t("title") },
  ];

  // Solo en la primera carga: al refrescar (sondeo) el panel sigue montado.
  if (enrollment.isLoading && !enrollment.data) return <LoadingState />;
  if (!enrollment.data) {
    return (
      <ErrorState
        message={enrollment.error ?? undefined}
        onRetry={enrollment.refetch}
      />
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader title={t("title")} description={t("description")} breadcrumbs={breadcrumbs} />
      <p className="text-sm text-muted-foreground">
        {enrollment.data.name} · {enrollment.data.status}
      </p>
      <IssuePanel
        enrollmentId={id}
        status={enrollment.data.status}
        counts={enrollment.data.counts}
        onChanged={enrollment.refetch}
      />
    </div>
  );
}
