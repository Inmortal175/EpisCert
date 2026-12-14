import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";

import { describe, expect, it } from "vitest";

// RNF-45. Host: ../docs. Contenedor del frontend: /docs (montado en solo lectura).
const DOCS_CANDIDATES = [resolve(process.cwd(), "../docs"), "/docs"];
const DOCS =
  DOCS_CANDIDATES.find((dir) => existsSync(join(dir, "spec", "03-requirements.md"))) ??
  DOCS_CANDIDATES[0];
const FRONTEND_APP = resolve(process.cwd(), "app");
const WIKI_PAGES = join(DOCS, "wiki", "wiki");

function pageRoutes(dir: string, base = ""): string[] {
  return readdirSync(dir).flatMap((entry) => {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) {
      return pageRoutes(full, `${base}/${entry}`);
    }
    return entry === "page.tsx" ? [base || "/"] : [];
  });
}

function wikiText(dir: string): string {
  return readdirSync(dir)
    .map((entry) => {
      const full = join(dir, entry);
      if (statSync(full).isDirectory()) {
        return wikiText(full);
      }
      return entry.endsWith(".md") ? readFileSync(full, "utf-8") : "";
    })
    .join("\n");
}

describe("wiki de la aplicación: cobertura de rutas del frontend (RNF-45)", () => {
  it("documents every app page route in backticks", () => {
    const text = wikiText(WIKI_PAGES);
    const routes = pageRoutes(FRONTEND_APP);

    expect(routes.length).toBeGreaterThan(0);
    const missing = routes.filter((route) => !text.includes(`\`${route}\``));
    expect(missing).toEqual([]);
  }, 30_000); // lee todo el wiki con E/S síncrona: en máquinas cargadas supera los 5 s por defecto
});
