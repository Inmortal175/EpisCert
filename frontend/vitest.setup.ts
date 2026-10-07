import "@testing-library/jest-dom/vitest";

if (!window.HTMLElement.prototype.hasPointerCapture) {
  window.HTMLElement.prototype.hasPointerCapture = () => false;
}

if (!window.HTMLElement.prototype.scrollIntoView) {
  window.HTMLElement.prototype.scrollIntoView = () => undefined;
}

if (!window.ResizeObserver) {
  window.ResizeObserver = class ResizeObserver {
    observe() {
      // no-op para tests
    }
    unobserve() {
      // no-op para tests
    }
    disconnect() {
      // no-op para tests
    }
  } as unknown as typeof ResizeObserver;
}

// jsdom no implementa canvas 2d; devolvemos un contexto mínimo para pdfjs.
HTMLCanvasElement.prototype.getContext = function getContext(
  this: HTMLCanvasElement,
  contextId: string,
) {
  if (contextId === "2d") {
    return {} as unknown as CanvasRenderingContext2D;
  }
  return null;
} as unknown as typeof HTMLCanvasElement.prototype.getContext;
