/**
 * Cálculo de luminancia relativa WCAG y foreground color legible.
 *
 * Ref: https://www.w3.org/TR/WCAG20/#relativeluminancedef
 */

/**
 * Convierte un color hex (#RRGGBB) a sus componentes RGB.
 * @param hex Código hex como #RRGGBB
 * @returns [r, g, b] en rango [0, 1]
 */
function hexToRgb(hex: string): [number, number, number] {
  const match = hex.match(/^#?([0-9A-Fa-f]{6})$/);
  if (!match) {
    throw new Error(`Color hex inválido: ${hex}`);
  }

  const num = parseInt(match[1], 16);
  const r = ((num >> 16) & 255) / 255;
  const g = ((num >> 8) & 255) / 255;
  const b = (num & 255) / 255;

  return [r, g, b];
}

/**
 * Calcula el canal RsRGB según WCAG (aplica gamma correction).
 */
function getLinearChannel(channel: number): number {
  if (channel <= 0.03928) {
    return channel / 12.92;
  }
  return Math.pow((channel + 0.055) / 1.055, 2.4);
}

/**
 * Calcula la luminancia relativa de un color según WCAG.
 * @param hex Código hex #RRGGBB
 * @returns Valor entre 0 (black) y 1 (white)
 */
export function getRelativeLuminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex);

  const r_lin = getLinearChannel(r);
  const g_lin = getLinearChannel(g);
  const b_lin = getLinearChannel(b);

  return 0.2126 * r_lin + 0.7152 * g_lin + 0.0722 * b_lin;
}

/**
 * Determina si el texto blanco es legible sobre un background.
 * Retorna true si blanco es mejor, false si negro es mejor.
 * @param hex Color de background en formato #RRGGBB
 * @returns true para white foreground, false para black foreground
 */
export function shouldUseWhiteText(hex: string): boolean {
  const luminance = getRelativeLuminance(hex);
  // Umbral típico: 0.179 (punto medio entre black y white en escala WCAG)
  return luminance < 0.179;
}

/**
 * Retorna el color foreground (#RRGGBB) más legible para un background dado.
 * @param hex Color de background
 * @returns "#ffffff" (blanco) o "#000000" (negro)
 */
export function getForegroundColor(hex: string): string {
  return shouldUseWhiteText(hex) ? "#ffffff" : "#000000";
}
