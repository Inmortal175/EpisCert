"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import { ErrorState } from "@/components/data/error-state";
import { Button } from "@/components/ui/button";
import { useApiErrorMessage } from "@/lib/api/hooks";
import {
  createFieldPlacement,
  createImagePlacement,
  deletePlacement,
  updatePlacement,
} from "@/lib/api/resources";
import { diffPlacements } from "@/lib/editor/diff";
import { behaviorOf } from "@/lib/editor/placement-kinds";
import {
  toFieldPlacementWrite,
  toImagePlacementWrite,
  toWritePayload,
} from "@/lib/editor/payloads";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

export function SaveButton({
  templateVersionId,
  readOnly = false,
}: {
  templateVersionId: string;
  readOnly?: boolean;
}) {
  const t = useTranslations("Editor");
  const getErrorMessage = useApiErrorMessage();

  const placements = useTemplateEditorStore((state) => state.placements);
  const originalPlacements = useTemplateEditorStore(
    (state) => state.originalPlacements,
  );
  const dirty = useTemplateEditorStore((state) => state.dirty);
  const isSaving = useTemplateEditorStore((state) => state.isSaving);
  const setIsSaving = useTemplateEditorStore((state) => state.setIsSaving);
  const markSaved = useTemplateEditorStore((state) => state.markSaved);
  const assignIds = useTemplateEditorStore((state) => state.assignIds);

  const [error, setError] = useState<string | null>(null);

  async function handleSave() {
    setError(null);
    setIsSaving(true);
    try {
      const { toCreate, toUpdate, toDelete } = diffPlacements(
        originalPlacements,
        placements,
      );

      const created: { key: string; id: string }[] = [];
      for (const placement of toCreate) {
        const read =
          behaviorOf(placement.kind).persistedAs === "field"
            ? await createFieldPlacement(
                templateVersionId,
                toFieldPlacementWrite(placement),
              )
            : await createImagePlacement(
                templateVersionId,
                toImagePlacementWrite(placement),
              );
        if (read.id) {
          created.push({ key: placement.key, id: read.id });
        }
      }

      for (const placement of toUpdate) {
        if (placement.id) {
          await updatePlacement(
            templateVersionId,
            placement.id,
            toWritePayload(placement),
          );
        }
      }

      for (const id of toDelete) {
        await deletePlacement(templateVersionId, id);
      }

      assignIds(created);
      markSaved();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="space-y-2">
      {error ? <ErrorState message={error} /> : null}
      <Button
        type="button"
        onClick={handleSave}
        disabled={readOnly || isSaving || !dirty}
      >
        {isSaving ? t("saving") : t("save")}
      </Button>
    </div>
  );
}
