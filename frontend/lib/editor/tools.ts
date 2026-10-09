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

function _edges(box: Box): { x: number[]; y: number[] } {
  return {
    x: [box.x_ratio, box.x_ratio + box.w_ratio / 2, box.x_ratio + box.w_ratio],
    y: [box.y_ratio, box.y_ratio + box.h_ratio / 2, box.y_ratio + box.h_ratio],
  };
}

/**
 * Ajusta el box para alinear sus bordes/centros con los de otros objetos
 * dentro de `threshold` (guías de alineación tipo Konva Canvas Editor).
 */
export function snapToObjects<T extends Box>(
  box: T,
  others: Box[],
  threshold = 0.01,
): T {
  if (others.length === 0) {
    return { ...box };
  }
  const mine = _edges(box);
  let deltaX = 0;
  let deltaY = 0;
  let bestX = threshold;
  let bestY = threshold;

  for (const other of others) {
    const theirs = _edges(other);
    for (const mx of mine.x) {
      for (const ox of theirs.x) {
        const diff = ox - mx;
        if (Math.abs(diff) <= bestX) {
          bestX = Math.abs(diff);
          deltaX = diff;
        }
      }
    }
    for (const my of mine.y) {
      for (const oy of theirs.y) {
        const diff = oy - my;
        if (Math.abs(diff) <= bestY) {
          bestY = Math.abs(diff);
          deltaY = diff;
        }
      }
    }
  }

  return {
    ...box,
    x_ratio: roundRatio(box.x_ratio + deltaX),
    y_ratio: roundRatio(box.y_ratio + deltaY),
  };
}
