import { roundRatio } from "@/lib/editor/coordinates";

export interface Box {
  x_ratio: number;
  y_ratio: number;
  w_ratio: number;
  h_ratio: number;
}

function roundToStep(value: number, step: number): number {
  return roundRatio(Math.round(value / step) * step);
}

/** Ajusta los ratios del box al múltiplo de `step` más cercano (R3). */
export function snapToGrid<T extends Box>(box: T, step: number): T {
  if (step <= 0) {
    return { ...box };
  }
  return {
    ...box,
    x_ratio: roundToStep(box.x_ratio, step),
    y_ratio: roundToStep(box.y_ratio, step),
    w_ratio: roundToStep(box.w_ratio, step),
    h_ratio: roundToStep(box.h_ratio, step),
  };
}

export function alignLeft<T extends Box>(box: T): T {
  return { ...box, x_ratio: 0 };
}

export function alignRight<T extends Box>(box: T): T {
  return { ...box, x_ratio: roundRatio(1 - box.w_ratio) };
}

export function alignCenterH<T extends Box>(box: T): T {
  return { ...box, x_ratio: roundRatio((1 - box.w_ratio) / 2) };
}

export function alignTop<T extends Box>(box: T): T {
  return { ...box, y_ratio: 0 };
}

export function alignMiddleV<T extends Box>(box: T): T {
  return { ...box, y_ratio: roundRatio((1 - box.h_ratio) / 2) };
}

export function alignBottom<T extends Box>(box: T): T {
  return { ...box, y_ratio: roundRatio(1 - box.h_ratio) };
}
