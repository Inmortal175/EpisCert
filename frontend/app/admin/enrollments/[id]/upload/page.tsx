"use client";

import { useParams } from "next/navigation";
import { useTranslations } from "next-intl";

import { PageHeader } from "@/components/admin/page-header";
import { ExcelUploadForm } from "@/components/admin/enrollments/excel-upload-form";
import { ParticipantForm } from "@/components/admin/enrollments/participant-form";
import { ErrorState } from "@/components/data/error-state";
import { LoadingState } from "@/components/data/loading-state";
import { useApiQuery } from "@/lib/api/hooks";
import { retrieveEnrollment } from "@/lib/api/resources";

export default function EnrollmentUploadPage() {
  const t = useTranslations("Enrollments.upload");
  const params = useParams<{ id: string }>();
  const id = params.id;
  const enrollment = useApiQuery(`enrollment:${id}`, () =>
    retrieveEnrollment(id),
  );

  if (enrollment.isLoading) return <LoadingState />;
  if (enrollment.error || !enrollment.data) {
    return (
      <ErrorState
        message={enrollment.error ?? undefined}
        onRetry={enrollment.refetch}
      />
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader title={t("title")} description={t("description")} />
      <p className="text-sm text-muted-foreground">
        {t("enrollment")}: {enrollment.data.name}
      </p>
      <ExcelUploadForm
        enrollmentId={id}
        certificateTypeId={enrollment.data.certificate_type_id}
      />
      <ParticipantForm
        enrollmentId={id}
        certificateTypeId={enrollment.data.certificate_type_id}
      />
    </div>
  );
}
