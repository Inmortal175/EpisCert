"use client";

import { useTranslations } from "next-intl";
import { RotateCcw } from "lucide-react";

import { EditParticipantDialog } from "@/components/admin/enrollments/edit-participant-dialog";
import { Button } from "@/components/ui/button";
import { useApiMutation } from "@/lib/api/hooks";
import {
  retryPersonEnrollment,
  type PersonEnrollment,
} from "@/lib/api/resources";

export function ParticipantActions({
  enrollmentId,
  certificateTypeId,
  personEnrollment,
  onChanged,
}: {
  enrollmentId: string;
  certificateTypeId: string;
  personEnrollment: PersonEnrollment;
  onChanged: () => void;
}) {
  const t = useTranslations("Enrollments");
  const retry = useApiMutation((personEnrollmentId: string) =>
    retryPersonEnrollment(enrollmentId, personEnrollmentId),
  );

  return (
    <div className="flex justify-end gap-1">
      <EditParticipantDialog
        enrollmentId={enrollmentId}
        certificateTypeId={certificateTypeId}
        personEnrollment={personEnrollment}
        onUpdated={onChanged}
      />
      {personEnrollment.status === "error" ? (
        <Button
          variant="ghost"
          size="sm"
          disabled={retry.isLoading}
          onClick={async () => {
            try {
              await retry.mutate(personEnrollment.id);
              onChanged();
            } catch {
              // el error se refleja en retry.error
            }
          }}
        >
          <RotateCcw className="h-4 w-4" />
          {t("actions.retry")}
        </Button>
      ) : null}
    </div>
  );
}
