"use client";

import { useTranslations } from "next-intl";
import {
  AlignCenterHorizontal,
  AlignCenterVertical,
  AlignEndHorizontal,
  AlignEndVertical,
  AlignStartHorizontal,
  AlignStartVertical,
  ArrowDownToLine,
  ArrowUpToLine,
  Copy,
  Redo2,
  Trash2,
  Undo2,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  alignBottom,
  alignCenterH,
  alignLeft,
  alignMiddleV,
  alignRight,
  alignTop,
  type Box,
} from "@/lib/editor/tools";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

const ALIGNMENTS = [
  { labelKey: "align.left", apply: alignLeft, Icon: AlignStartVertical },
  { labelKey: "align.centerH", apply: alignCenterH, Icon: AlignCenterHorizontal },
  { labelKey: "align.right", apply: alignRight, Icon: AlignEndVertical },
  { labelKey: "align.top", apply: alignTop, Icon: AlignStartHorizontal },
  { labelKey: "align.middleV", apply: alignMiddleV, Icon: AlignCenterVertical },
  { labelKey: "align.bottom", apply: alignBottom, Icon: AlignEndHorizontal },
] as const;

function Separator() {
  return <span className="mx-1 h-6 w-px bg-border" aria-hidden="true" />;
}

export function EditorToolbar({ readOnly = false }: { readOnly?: boolean }) {
  const t = useTranslations("Editor");

  const selectedId = useTemplateEditorStore((state) => state.selectedId);
  const selectedKeys = useTemplateEditorStore((state) => state.selectedKeys);
  const placements = useTemplateEditorStore((state) => state.placements);
  const historyIndex = useTemplateEditorStore((state) => state.historyIndex);
  const historyLength = useTemplateEditorStore((state) => state.history.length);
  const snapStep = useTemplateEditorStore((state) => state.snapStep);
  const setSnapStep = useTemplateEditorStore((state) => state.setSnapStep);
  const updatePlacement = useTemplateEditorStore((state) => state.updatePlacement);
  const duplicatePlacement = useTemplateEditorStore(
    (state) => state.duplicatePlacement,
  );
  const bringSelectedToFront = useTemplateEditorStore(
    (state) => state.bringSelectedToFront,
  );
  const sendSelectedToBack = useTemplateEditorStore(
    (state) => state.sendSelectedToBack,
  );
  const removeSelected = useTemplateEditorStore((state) => state.removeSelected);
  const undo = useTemplateEditorStore((state) => state.undo);
  const redo = useTemplateEditorStore((state) => state.redo);

  const hasSelection = selectedKeys.length > 0;
  const needsSelection = readOnly || !hasSelection;
  const canUndo = !readOnly && historyIndex > 0;
  const canRedo = !readOnly && historyIndex < historyLength - 1;
  // INV-09 / T-123: solo se puede duplicar ImagePlacements.
  const selectedPlacements = placements.filter((placement) =>
    selectedKeys.includes(placement.key),
  );
  const canDuplicate =
    selectedPlacements.length > 0 &&
    selectedPlacements.every((placement) => placement.kind === "image");

  function duplicateSelected() {
    selectedKeys.forEach((key) => duplicatePlacement(key));
  }

  function alignSelected(apply: (box: Box) => Box) {
    if (!selectedId) {
      return;
    }
    const placement = placements.find((item) => item.key === selectedId);
    if (!placement) {
      return;
    }
    updatePlacement(
      selectedId,
      apply({
        x_ratio: placement.x_ratio,
        y_ratio: placement.y_ratio,
        w_ratio: placement.w_ratio,
        h_ratio: placement.h_ratio,
      }),
    );
  }

  return (
    <div
      role="toolbar"
      aria-label={t("toolbar")}
      className="flex flex-wrap items-center gap-1 rounded-md border bg-background p-1"
    >
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={t("undo")}
        disabled={!canUndo}
        onClick={undo}
      >
        <Undo2 className="h-4 w-4" />
      </Button>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={t("redo")}
        disabled={!canRedo}
        onClick={redo}
      >
        <Redo2 className="h-4 w-4" />
      </Button>

      <Separator />

      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={t("duplicate")}
        disabled={!canDuplicate || readOnly}
        onClick={duplicateSelected}
      >
        <Copy className="h-4 w-4" />
      </Button>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={t("bringToFront")}
        disabled={needsSelection}
        onClick={bringSelectedToFront}
      >
        <ArrowUpToLine className="h-4 w-4" />
      </Button>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={t("sendToBack")}
        disabled={needsSelection}
        onClick={sendSelectedToBack}
      >
        <ArrowDownToLine className="h-4 w-4" />
      </Button>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={t("deletePlacement")}
        disabled={needsSelection}
        onClick={removeSelected}
      >
        <Trash2 className="h-4 w-4" />
      </Button>

      <Separator />

      {ALIGNMENTS.map(({ labelKey, apply, Icon }) => (
        <Button
          key={labelKey}
          type="button"
          variant="ghost"
          size="icon"
          aria-label={t(labelKey)}
          disabled={needsSelection}
          onClick={() => alignSelected(apply)}
        >
          <Icon className="h-4 w-4" />
        </Button>
      ))}

      <Separator />

      <Select
        value={String(snapStep)}
        onValueChange={(value) => setSnapStep(Number(value))}
      >
        <SelectTrigger className="w-36" aria-label={t("snap.label")}>
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="0">{t("snap.off")}</SelectItem>
          <SelectItem value="0.01">{t("snap.p1")}</SelectItem>
          <SelectItem value="0.02">{t("snap.p2")}</SelectItem>
          <SelectItem value="0.05">{t("snap.p5")}</SelectItem>
        </SelectContent>
      </Select>
    </div>
  );
}
