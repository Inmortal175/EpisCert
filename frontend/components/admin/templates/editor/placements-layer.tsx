"use client";

import { useEffect, useRef } from "react";
import { Group, Rect, Text, Transformer } from "react-konva";

import type Konva from "konva";

import { boxToKonva, konvaToBox } from "@/lib/editor/coordinates";
import { snapToGrid } from "@/lib/editor/tools";
import { shortId } from "@/lib/format";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

export function PlacementsLayer({
  fieldLabels,
  readOnly = false,
}: {
  fieldLabels: Record<string, string>;
  readOnly?: boolean;
}) {
  const placements = useTemplateEditorStore((state) => state.placements);
  const pdfSize = useTemplateEditorStore((state) => state.pdfSize);
  const zoom = useTemplateEditorStore((state) => state.zoom);
  const page = useTemplateEditorStore((state) => state.page);
  const snapStep = useTemplateEditorStore((state) => state.snapStep);
  const selectedId = useTemplateEditorStore((state) => state.selectedId);
  const select = useTemplateEditorStore((state) => state.select);
  const updatePlacement = useTemplateEditorStore((state) => state.updatePlacement);
  const removePlacement = useTemplateEditorStore((state) => state.removePlacement);
  const duplicatePlacement = useTemplateEditorStore(
    (state) => state.duplicatePlacement,
  );
  const undo = useTemplateEditorStore((state) => state.undo);
  const redo = useTemplateEditorStore((state) => state.redo);

  const rectRefs = useRef<Record<string, Konva.Rect | null>>({});
  const transformerRef = useRef<Konva.Transformer | null>(null);

  useEffect(() => {
    const transformer = transformerRef.current;
    if (transformer === null) {
      return;
    }
    const node = selectedId ? rectRefs.current[selectedId] : null;
    transformer.nodes(node ? [node] : []);
    transformer.getLayer()?.batchDraw();
  }, [selectedId, placements, page, zoom]);

  useEffect(() => {
    if (readOnly) {
      return;
    }
    function handleKeyDown(event: KeyboardEvent) {
      const modifier = event.ctrlKey || event.metaKey;
      const key = event.key.toLowerCase();

      if (modifier && key === "d" && selectedId) {
        event.preventDefault();
        duplicatePlacement(selectedId);
        return;
      }
      if (modifier && key === "z") {
        event.preventDefault();
        if (event.shiftKey) {
          redo();
        } else {
          undo();
        }
        return;
      }
      if (selectedId && (event.key === "Delete" || event.key === "Backspace")) {
        removePlacement(selectedId);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [
    readOnly,
    selectedId,
    removePlacement,
    duplicatePlacement,
    undo,
    redo,
  ]);

  if (pdfSize === null) {
    return null;
  }

  const label = (placementId: string | undefined, kind: string) => {
    if (kind === "image") {
      return "IMG";
    }
    if (placementId) {
      return fieldLabels[placementId] ?? shortId(placementId);
    }
    return "?";
  };

  return (
    <>
      {placements
        .filter((placement) => placement.page === page)
        .map((placement) => {
          const box = boxToKonva(placement, pdfSize, zoom);
          const isSelected = selectedId === placement.key;
          return (
            <Group key={placement.key}>
              <Rect
                ref={(node) => {
                  rectRefs.current[placement.key] = node;
                }}
                x={box.x}
                y={box.y}
                width={box.width}
                height={box.height}
                stroke={isSelected ? "#2563eb" : "#64748b"}
                strokeWidth={1}
                fill={isSelected ? "rgba(37,99,235,0.12)" : "rgba(100,116,139,0.10)"}
                draggable={!readOnly}
                onClick={() => select(placement.key)}
                onTap={() => select(placement.key)}
                onDragEnd={(event) => {
                  const node = event.target;
                  const box = konvaToBox(
                    {
                      x: node.x(),
                      y: node.y(),
                      width: node.width() * node.scaleX(),
                      height: node.height() * node.scaleY(),
                    },
                    pdfSize,
                    zoom,
                  );
                  updatePlacement(
                    placement.key,
                    snapStep > 0 ? snapToGrid(box, snapStep) : box,
                  );
                }}
                onTransformEnd={(event) => {
                  const node = event.target;
                  const scaleX = node.scaleX();
                  const scaleY = node.scaleY();
                  node.scaleX(1);
                  node.scaleY(1);
                  const width = Math.max(1, node.width() * scaleX);
                  const height = Math.max(1, node.height() * scaleY);
                  node.width(width);
                  node.height(height);
                  updatePlacement(
                    placement.key,
                    konvaToBox(
                      { x: node.x(), y: node.y(), width, height },
                      pdfSize,
                      zoom,
                    ),
                  );
                }}
              />
              <Text
                x={box.x + 3}
                y={box.y + 3}
                text={label(placement.field_definition_id, placement.kind)}
                fontSize={10}
                fill="#0f172a"
                listening={false}
              />
            </Group>
          );
        })}

      {!readOnly && selectedId ? (
        <Transformer
          ref={transformerRef}
          rotateEnabled={false}
          boundBoxFunc={(oldBox, newBox) =>
            newBox.width < 8 || newBox.height < 4 ? oldBox : newBox
          }
        />
      ) : null}
    </>
  );
}
