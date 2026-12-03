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

// Global mocks para dependencias comunes en tests
import { vi } from "vitest";

// Mock de react-query
vi.mock("@tanstack/react-query", () => ({
  useQuery: vi.fn(() => ({
    data: null,
    isLoading: false,
    isError: false,
    error: null,
  })),
  useMutation: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
    isSuccess: false,
    error: null,
    data: null,
  })),
  useQueryClient: vi.fn(() => ({
    invalidateQueries: vi.fn(),
    setQueryData: vi.fn(),
  })),
}));

// Mock de hookform/resolvers
vi.mock("@hookform/resolvers/zod", () => ({
  zodResolver: vi.fn((schema) => (data: unknown) => {
    try {
      schema.parse(data);
      return { values: data, errors: {} };
    } catch (error: unknown) {
      const zodLike = error as {
        flatten?: () => { fieldErrors?: Record<string, unknown> };
      };
      return { values: {}, errors: zodLike.flatten?.().fieldErrors || {} };
    }
  }),
}));
