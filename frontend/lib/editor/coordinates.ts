export const RATIO_DECIMALS = 5;

export interface Size {
  width: number;
  height: number;
}

export interface RatioBox {
  x_ratio: number;
  y_ratio: number;
  w_ratio: number;
  h_ratio: number;
}

export interface KonvaBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

/** Redondea a 5 decimales (NUMERIC(6,5) del backend). */
export function roundRatio(value: number): number {
  return Number(value.toFixed(RATIO_DECIMALS));
}

/** Restringe un valor al rango [min, max]. */
export function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

export function pixelToRatio(pixel: number, total: number): number {
  if (total <= 0) {
    return 0;
  }
  return roundRatio(pixel / total);
}

export function ratioToPixel(ratio: number, total: number): number {
  return ratio * total;
}

export function boxToKonva(box: RatioBox, size: Size, zoom = 1): KonvaBox {
  return {
    x: ratioToPixel(box.x_ratio, size.width) * zoom,
    y: ratioToPixel(box.y_ratio, size.height) * zoom,
    width: ratioToPixel(box.w_ratio, size.width) * zoom,
    height: ratioToPixel(box.h_ratio, size.height) * zoom,
  };
}

export function konvaToBox(box: KonvaBox, size: Size, zoom = 1): RatioBox {
  const widthPx = size.width * zoom;
  const heightPx = size.height * zoom;
  return {
    x_ratio: pixelToRatio(box.x, widthPx),
    y_ratio: pixelToRatio(box.y, heightPx),
    w_ratio: pixelToRatio(box.width, widthPx),
    h_ratio: pixelToRatio(box.height, heightPx),
  };
}
