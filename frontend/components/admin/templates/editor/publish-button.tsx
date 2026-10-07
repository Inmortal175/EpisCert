"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import { ErrorState } from "@/components/data/error-state";
import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api-client";
import { useApiErrorMessage } from "@/lib/api/hooks";
import { publishTemplateVersion } from "@/lib/api/resources";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

export function PublishButton({
  templateVersionId,
  onPublished,
  readOnly = false,
}: {
  templateVersionId: string;
  onPublished: () => void;
  readOnly?: boolean;
}) {
  const t = useTranslations("Editor");
  const getErrorMessage = useApiErrorMessage();
  const placements = useTemplateEditorStore((state) => state.placements);
  const dirty = useTemplateEditorStore((state) => state.dirty);

  const [error, setError] = useState<string | null>(null);

  async function handlePublish() {
    setError(null);
    try {
      await publishTemplateVersion(templateVersionId);
      onPublished();
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.problem?.code === "template_has_no_placements") {
          setError(t("publishErrorNoPlacements"));
          return;
        }
        if (err.problem?.code === "version_already_published") {
          setError(t("publishErrorAlready"));
          return;
        }
      }
      setError(getErrorMessage(err));
    }
  }

  const disabled = readOnly || (placements.length === 0 && !dirty);

  return (
    <div className="space-y-2">
      {error ? <ErrorState message={error} /> : null}
      <ConfirmDialog
        trigger={<Button disabled={disabled}>{t("publish")}</Button>}
        title={t("publishTitle")}
        description={t("publishDescription")}
        confirmLabel={t("publishConfirm")}
        onConfirm={handlePublish}
      />
    </div>
  );
}
