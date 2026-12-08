"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Image as KonvaImage, Group, Rect, Text, Transformer } from "react-konva";

import type Konva from "konva";

import { assetContentUrl } from "@/lib/api/resources";
import { withBasePath } from "@/lib/config";
import { boxToKonva, konvaToBox } from "@/lib/editor/coordinates";
import { behaviorOf } from "@/lib/editor/placement-kinds";
import { snapToGrid, snapToObjects } from "@/lib/editor/tools";
import { shortId } from "@/lib/format";
import {
  useTemplateEditorStore,
  type EditorPlacement,
} from "@/lib/stores/template-editor-store";
import { DEFAULT_PARAGRAPH_FORMAT } from "@/lib/validation";

const DEFAULT_NUDGE = 0.01;

function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false;
  }
  const tag = target.tagName.toLowerCase();
  return (
    tag === "input" ||
    tag === "textarea" ||
    tag === "select" ||
    target.isContentEditable
  );
}

/** Carga los HTMLImageElement de los assets usados por los image placements. */
function useAssetImages(placements: { kind: string; asset_id?: string }[]) {
  const [images, setImages] = useState<Record<string, HTMLImageElement>>({});
  const assetKey = useMemo(
    () =>
      Array.from(
        new Set(
          placements
            .filter((placement) => placement.kind === "image" && placement.asset_id)
            .map((placement) => placement.asset_id as string),
        ),
      ).join(","),
    [placements],
  );

  useEffect(() => {
    const ids = assetKey ? assetKey.split(",") : [];
    if (ids.length === 0) {
      setImages({});
      return;
    }
    let active = true;
    const loaded: Record<string, HTMLImageElement> = {};
    let pending = ids.length;
    for (const id of ids) {
      const image = new window.Image();
      const done = () => {
        pending -= 1;
        if (active && pending === 0) {
          setImages({ ...loaded });
        }
      };
      image.onload = () => {
        loaded[id] = image;
        done();
      };
      image.onerror = done;
      image.crossOrigin = "use-credentials";
      image.src = assetContentUrl(id);
    }
    return () => {
      active = false;
    };
  }, [assetKey]);

  return images;
}

/** Imagen del QR simulado que se dibuja en el lienzo (RN-06.13, T-243). */
function useQrPlaceholder(enabled: boolean): HTMLImageElement | undefined {
  const [image, setImage] = useState<HTMLImageElement | undefined>(undefined);
  useEffect(() => {
    if (!enabled || image) {
      return;
    }
    let active = true;
    const element = new window.Image();
    element.onload = () => {
      if (active) setImage(element);
    };
    element.src = withBasePath("/qr-placeholder.svg");
    return () => {
      active = false;
    };
  }, [enabled, image]);
  return image;
}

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
  const selectedKeys = useTemplateEditorStore((state) => state.selectedKeys);
  const select = useTemplateEditorStore((state) => state.select);
  const toggleSelect = useTemplateEditorStore((state) => state.toggleSelect);
  const selectNone = useTemplateEditorStore((state) => state.selectNone);
  const updatePlacement = useTemplateEditorStore((state) => state.updatePlacement);
  const removeSelected = useTemplateEditorStore((state) => state.removeSelected);
  const duplicatePlacement = useTemplateEditorStore(
    (state) => state.duplicatePlacement,
  );
  const nudgeSelected = useTemplateEditorStore((state) => state.nudgeSelected);
  const undo = useTemplateEditorStore((state) => state.undo);
  const redo = useTemplateEditorStore((state) => state.redo);

  const rectRefs = useRef<Record<string, Konva.Node | null>>({});
  const transformerRef = useRef<Konva.Transformer | null>(null);
  const images = useAssetImages(placements);
  const qrImage = useQrPlaceholder(placements.some((p) => p.kind === "qr"));
  // El Transformer conserva la proporción si la selección incluye un QR.
  const keepRatio = placements.some(
    (p) => selectedKeys.includes(p.key) && behaviorOf(p.kind).keepRatio,
  );

  useEffect(() => {
    const transformer = transformerRef.current;
    if (transformer === null) {
      return;
    }
    const nodes = selectedKeys
      .map((key) => rectRefs.current[key])
      .filter((node): node is Konva.Node => Boolean(node));
    transformer.nodes(nodes);
    transformer.getLayer()?.batchDraw();
  }, [selectedKeys, placements, page, zoom, images, qrImage]);

  useEffect(() => {
    if (readOnly) {
      return;
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (isEditableTarget(event.target)) {
        return;
      }
      const modifier = event.ctrlKey || event.metaKey;
      const key = event.key.toLowerCase();

      if (event.key === "Escape") {
        selectNone();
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
      if(modifier && key === "d" && selectedKeys.length > 0) {
        event.preventDefault();
        selectedKeys.forEach((selected) => duplicatePlacement(selected));
        return;
      }
      if (selectedKeys.length === 0) {
        return;
      }
      if (event.key === "Delete" || event.key === "Backspace") {
        event.preventDefault();
        removeSelected();
        return;
      }
      const step = snapStep > 0 ? snapStep : DEFAULT_NUDGE;
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        nudgeSelected(-step, 0);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        nudgeSelected(step, 0);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        nudgeSelected(0, -step);
      } else if (event.key === "ArrowDown") {
        event.preventDefault();
        nudgeSelected(0, step);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [
    readOnly,
    selectedKeys,
    removeSelected,
    duplicatePlacement,
    nudgeSelected,
    undo,
    redo,
    snapStep,
    selectNone,
  ]);

  if (pdfSize === null) {
    return null;
  }

  const label = (placementId: string | undefined, kind: EditorPlacement["kind"]) => {
    if (kind === "image") {
      return "IMG";
    }
    if (kind === "qr") {
      return "QR";
    }
    if (placementId) {
      return fieldLabels[placementId] ?? shortId(placementId);
    }
    return "?";
  };

  const visible = placements
    .filter((placement) => placement.page === page)
    .slice()
    .sort((a, b) => a.z_index - b.z_index);

  return (
    <>
      {visible.map((placement) => {
        const box = boxToKonva(placement, pdfSize, 1);
        const isSelected = selectedKeys.includes(placement.key);
        const image =
          placement.kind === "qr"
            ? qrImage
            : placement.kind === "image" && placement.asset_id
              ? images[placement.asset_id]
              : undefined;
        const format = placement.paragraph_format ?? DEFAULT_PARAGRAPH_FORMAT;
        const rawText = `${format.prefix}${label(
          placement.field_definition_id,
          placement.kind,
        )}${format.suffix}`;
        const displayText = format.uppercase ? rawText.toUpperCase() : rawText;
        const fontStyle =
          [format.bold ? "bold" : null, format.italic ? "italic" : null]
            .filter(Boolean)
            .join(" ") || "normal";

        const handleSelect = (event: Konva.KonvaEventObject<MouseEvent | TouchEvent>) => {
          const native = event.evt as MouseEvent;
          if (native && "shiftKey" in native && native.shiftKey) {
            toggleSelect(placement.key);
          } else {
            select(placement.key);
          }
        };

        const handleDragEnd = (event: Konva.KonvaEventObject<DragEvent>) => {
          const node = event.target;
          const nextBox = konvaToBox(
            {
              x: node.x(),
              y: node.y(),
              width: node.width() * node.scaleX(),
              height: node.height() * node.scaleY(),
            },
            pdfSize,
            1,
          );
          const gridBox =
            snapStep > 0 ? snapToGrid(nextBox, snapStep) : nextBox;
          const others = visible
            .filter((item) => item.key !== placement.key)
            .map((item) => ({
              x_ratio: item.x_ratio,
              y_ratio: item.y_ratio,
              w_ratio: item.w_ratio,
              h_ratio: item.h_ratio,
            }));
          updatePlacement(placement.key, snapToObjects(gridBox, others));
        };

        const handleTransformEnd = (
          event: Konva.KonvaEventObject<Event>,
        ) => {
          const node = event.target;
          const scaleX = node.scaleX();
          const scaleY = node.scaleY();
          node.scaleX(1);
          node.scaleY(1);
          const width = Math.max(1, node.width() * scaleX);
          const height = Math.max(1, node.height() * scaleY);
          node.width(width);
          node.height(height);
          updatePlacement(placement.key, {
            ...konvaToBox(
              { x: node.x(), y: node.y(), width, height },
              pdfSize,
              1,
            ),
            rotation: node.rotation(),
          });
        };

        const setRef = (node: Konva.Node | null) => {
          rectRefs.current[placement.key] = node;
        };

        return (
          <Group key={placement.key}>
            {image ? (
              <KonvaImage
                ref={setRef}
                image={image}
                x={box.x}
                y={box.y}
                width={box.width}
                height={box.height}
                rotation={placement.rotation ?? 0}
                stroke={isSelected ? "#2563eb" : "#64748b"}
                strokeWidth={1}
                draggable={!readOnly}
                onClick={handleSelect}
                onTap={handleSelect}
                onDragEnd={handleDragEnd}
                onTransformEnd={handleTransformEnd}
              />
            ) : (
              <Rect
                ref={setRef}
                x={box.x}
                y={box.y}
                width={box.width}
                height={box.height}
                rotation={placement.rotation ?? 0}
                stroke={isSelected ? "#2563eb" : "#64748b"}
                strokeWidth={1}
                fill={
                  isSelected ? "rgba(37,99,235,0.12)" : "rgba(100,116,139,0.10)"
                }
                draggable={!readOnly}
                onClick={handleSelect}
                onTap={handleSelect}
                onDragEnd={handleDragEnd}
                onTransformEnd={handleTransformEnd}
              />
            )}
            {!image ? (
              <Text
                x={box.x}
                y={box.y}
                width={box.width}
                height={box.height}
                rotation={placement.rotation ?? 0}
                text={displayText}
                fontSize={Number(format.font_size_pt)}
                fontFamily={format.font_family}
                fill={format.color_hex}
                align={format.align}
                verticalAlign={format.valign}
                fontStyle={fontStyle}
                textDecoration={format.underline ? "underline" : ""}
                lineHeight={Number(format.line_height)}
                listening={false}
              />
            ) : null}
          </Group>
        );
      })}

      {!readOnly && selectedKeys.length > 0 ? (
        <Transformer
          ref={transformerRef}
          rotateEnabled
          keepRatio={keepRatio}
          enabledAnchors={
            keepRatio
              ? ["top-left", "top-right", "bottom-left", "bottom-right"]
              : undefined
          }
          rotationSnaps={[0, 90, 180, 270]}
          rotationSnapTolerance={5}
          boundBoxFunc={(oldBox, newBox) =>
            newBox.width < 8 || newBox.height < 4 ? oldBox : newBox
          }
        />
      ) : null}
    </>
  );
}
