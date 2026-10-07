"use client";

import { create } from "zustand";

import { roundRatio } from "@/lib/editor/coordinates";
import type { ParagraphFormatValues } from "@/lib/validation";

export type PlacementKind = "field" | "image";

export interface EditorPlacement {
  /** Clave local estable (independiente del id del servidor). */
  key: string;
  /** Id del servidor; ausente si es nuevo y no guardado. */
  id?: string;
  kind: PlacementKind;
  page: number;
  x_ratio: number;
  y_ratio: number;
  w_ratio: number;
  h_ratio: number;
  z_index: number;
  field_definition_id?: string;
  asset_id?: string;
  only_if_presigned_false?: boolean;
  paragraph_format?: ParagraphFormatValues;
}

export interface EditorPdfSize {
  width: number;
  height: number;
}

export interface InitializePayload {
  templateVersionId: string;
  placements: EditorPlacement[];
  pdfSize?: EditorPdfSize | null;
  page?: number;
}

interface TemplateEditorState {
  templateVersionId: string | null;
  pdfSize: EditorPdfSize | null;
  page: number;
  zoom: number;
  snapStep: number;
  placements: EditorPlacement[];
  originalPlacements: EditorPlacement[];
  selectedId: string | null;
  dirty: boolean;
  isSaving: boolean;
  history: EditorPlacement[][];
  historyIndex: number;
  initialize: (payload: InitializePayload) => void;
  setPdfSize: (size: EditorPdfSize) => void;
  setPage: (page: number) => void;
  setZoom: (zoom: number) => void;
  setSnapStep: (step: number) => void;
  setIsSaving: (isSaving: boolean) => void;
  addPlacement: (
    placement: Omit<EditorPlacement, "key"> & { key?: string },
  ) => string;
  updatePlacement: (key: string, patch: Partial<EditorPlacement>) => void;
  removePlacement: (key: string) => void;
  duplicatePlacement: (key: string) => void;
  bringToFront: (key: string) => void;
  sendToBack: (key: string) => void;
  undo: () => void;
  redo: () => void;
  select: (key: string | null) => void;
  assignIds: (entries: { key: string; id: string }[]) => void;
  markSaved: () => void;
  reset: () => void;
}

const DUPLICATE_OFFSET = 0.02;

function clonePlacements(placements: EditorPlacement[]): EditorPlacement[] {
  return placements.map((placement) => ({ ...placement }));
}

function newKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `p-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

/** Añade un snapshot al historial y devuelve el nuevo estado (marca dirty). */
function withHistory(
  state: TemplateEditorState,
  placements: EditorPlacement[],
) {
  const history = [
    ...state.history.slice(0, state.historyIndex + 1),
    clonePlacements(placements),
  ];
  return {
    placements,
    history,
    historyIndex: history.length - 1,
    dirty: true,
  };
}

const initialState = {
  templateVersionId: null as string | null,
  pdfSize: null as EditorPdfSize | null,
  page: 1,
  zoom: 1,
  snapStep: 0.01,
  placements: [] as EditorPlacement[],
  originalPlacements: [] as EditorPlacement[],
  selectedId: null as string | null,
  dirty: false,
  isSaving: false,
  history: [[]] as EditorPlacement[][],
  historyIndex: 0,
};

export const useTemplateEditorStore = create<TemplateEditorState>((set) => ({
  ...initialState,

  initialize: ({ templateVersionId, placements, pdfSize = null, page = 1 }) => {
    const snapshot = clonePlacements(placements);
    return set({
      templateVersionId,
      placements: snapshot,
      originalPlacements: clonePlacements(placements),
      pdfSize,
      page,
      selectedId: null,
      dirty: false,
      isSaving: false,
      history: [clonePlacements(snapshot)],
      historyIndex: 0,
    });
  },

  setPdfSize: (size) => set({ pdfSize: size }),
  setPage: (page) => set({ page }),
  setZoom: (zoom) => set({ zoom }),
  setSnapStep: (step) => set({ snapStep: step }),
  setIsSaving: (isSaving) => set({ isSaving }),

  addPlacement: (placement) => {
    const key = placement.key ?? newKey();
    set((state) =>
      withHistory(state, [...state.placements, { ...placement, key }]),
    );
    set({ selectedId: key });
    return key;
  },

  updatePlacement: (key, patch) =>
    set((state) =>
      withHistory(
        state,
        state.placements.map((placement) =>
          placement.key === key ? { ...placement, ...patch } : placement,
        ),
      ),
    ),

  removePlacement: (key) =>
    set((state) => ({
      ...withHistory(
        state,
        state.placements.filter((placement) => placement.key !== key),
      ),
      selectedId: state.selectedId === key ? null : state.selectedId,
    })),

  duplicatePlacement: (key) =>
    set((state) => {
      const source = state.placements.find(
        (placement) => placement.key === key,
      );
      // INV-09 / T-123: un FieldPlacement es único por versión, no se puede duplicar.
      if (!source || source.kind !== "image") {
        return {};
      }
      const copy: EditorPlacement = {
        ...source,
        key: newKey(),
        id: undefined,
        x_ratio: roundRatio(source.x_ratio + DUPLICATE_OFFSET),
        y_ratio: roundRatio(source.y_ratio + DUPLICATE_OFFSET),
      };
      return {
        ...withHistory(state, [...state.placements, copy]),
        selectedId: copy.key,
      };
    }),

  bringToFront: (key) =>
    set((state) => {
      if (state.placements.length === 0) {
        return {};
      }
      const maxZ = Math.max(...state.placements.map((p) => p.z_index));
      return withHistory(
        state,
        state.placements.map((placement) =>
          placement.key === key
            ? { ...placement, z_index: maxZ + 1 }
            : placement,
        ),
      );
    }),

  sendToBack: (key) =>
    set((state) => {
      if (state.placements.length === 0) {
        return {};
      }
      const minZ = Math.min(...state.placements.map((p) => p.z_index));
      return withHistory(
        state,
        state.placements.map((placement) =>
          placement.key === key
            ? { ...placement, z_index: minZ - 1 }
            : placement,
        ),
      );
    }),

  undo: () =>
    set((state) => {
      if (state.historyIndex <= 0) {
        return {};
      }
      const index = state.historyIndex - 1;
      return {
        placements: clonePlacements(state.history[index]),
        historyIndex: index,
        dirty: true,
      };
    }),

  redo: () =>
    set((state) => {
      if (state.historyIndex >= state.history.length - 1) {
        return {};
      }
      const index = state.historyIndex + 1;
      return {
        placements: clonePlacements(state.history[index]),
        historyIndex: index,
        dirty: true,
      };
    }),

  select: (key) => set({ selectedId: key }),

  assignIds: (entries) =>
    set((state) => {
      const byKey = new Map(entries.map((entry) => [entry.key, entry.id]));
      return {
        placements: state.placements.map((placement) =>
          byKey.has(placement.key)
            ? { ...placement, id: byKey.get(placement.key) }
            : placement,
        ),
      };
    }),

  // markSaved reinicia el historial: undo/redo no cruzan el punto de guardado.
  markSaved: () =>
    set((state) => ({
      originalPlacements: clonePlacements(state.placements),
      dirty: false,
      history: [clonePlacements(state.placements)],
      historyIndex: 0,
    })),

  reset: () => set({ ...initialState }),
}));
