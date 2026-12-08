/**
 * Comportamiento por tipo de objeto del editor (RN-06.13, T-243).
 *
 * Strategy: cada tipo declara sus particularidades en un solo lugar en vez de
 * repartir `if (kind === ...)` por los componentes. El QR se persiste como
 * `ImagePlacement` (asset `kind=qr`), pero en el editor es un tipo propio.
 */
export type PlacementKind = "field" | "image" | "qr";

export interface PlacementBehavior {
  /** Clave i18n (namespace `Editor`) del nombre del objeto. */
  labelKey: "objectField" | "objectImage" | "objectQr";
  /** Se puede duplicar (INV-09: un campo es único; el QR es uno por versión). */
  canDuplicate: boolean;
  /** Mantiene la proporción al redimensionar en el lienzo. */
  keepRatio: boolean;
  /** Tipo de placement con el que se guarda en el backend. */
  persistedAs: "field" | "image";
}

const BEHAVIORS: Record<PlacementKind, PlacementBehavior> = {
  field: { labelKey: "objectField", canDuplicate: false, keepRatio: false, persistedAs: "field" },
  image: { labelKey: "objectImage", canDuplicate: true, keepRatio: false, persistedAs: "image" },
  qr: { labelKey: "objectQr", canDuplicate: false, keepRatio: true, persistedAs: "image" },
};

export function behaviorOf(kind: PlacementKind): PlacementBehavior {
  return BEHAVIORS[kind];
}

// --- Geometría del QR (siempre cuadrado en puntos del PDF) ---------------

const PT_PER_CM = 72 / 2.54;
/** Lado mínimo recomendado para que el QR se lea con un celular. */
export const MIN_QR_SIDE_CM = 2;
/** Lado con el que se agrega un QR nuevo. */
export const DEFAULT_QR_SIDE_CM = 2.5;

export interface PageSizePt {
  width: number;
  height: number;
}

interface SizeRatios {
  w_ratio: number;
  h_ratio: number;
}

function round5(value: number): number {
  return Math.round(value * 100_000) / 100_000;
}

/** Ratios de un cuadrado de `sideCm` de lado en una página de `page` puntos. */
export function qrBoxForSide(sideCm: number, page: PageSizePt): SizeRatios {
  const maxSidePt = Math.min(page.width, page.height);
  const sidePt = Math.min(sideCm * PT_PER_CM, maxSidePt);
  return {
    w_ratio: round5(sidePt / page.width),
    h_ratio: round5(sidePt / page.height),
  };
}

/** Lado del QR en cm, leído del ancho. */
export function qrSideCm(box: SizeRatios, page: PageSizePt): number {
  return Math.round(((box.w_ratio * page.width) / PT_PER_CM) * 100) / 100;
}

export function isQrTooSmall(box: SizeRatios, page: PageSizePt): boolean {
  return qrSideCm(box, page) < MIN_QR_SIDE_CM;
}
