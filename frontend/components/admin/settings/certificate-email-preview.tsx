"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  previewInstitutionEmail,
  type InstitutionSettings,
} from "@/lib/api/resources/institution";

type Props = { values: InstitutionSettings };

// Pausa tras el último cambio: evita una petición por cada tecla (RN-25.15).
const PREVIEW_DELAY_MS = 500;

// Anchos de la plantilla: la columna de escritorio (560 px) y un teléfono típico (RN-25.18).
const VIEWS = {
  desktop: { label: "Escritorio", width: 560 },
  mobile: { label: "Móvil", width: 390 },
} as const;
type View = keyof typeof VIEWS;

/**
 * Muestra el correo de certificado tal como lo recibirá el participante.
 * El HTML lo genera el servidor con el mismo renderizador del envío real.
 * El marco va sin `allow-scripts`: el contenido del correo nunca ejecuta código.
 */
export function CertificateEmailPreview({ values }: Props) {
  const [html, setHtml] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<View>("desktop");

  useEffect(() => {
    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const result = await previewInstitutionEmail(values);
        if (!cancelled) {
          setHtml(result);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo generar la vista previa.");
        }
      }
    }, PREVIEW_DELAY_MS);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [values]);

  return (
    <div className="space-y-3">
      <div className="flex justify-end gap-2" role="group" aria-label="Vista del correo">
        {(Object.keys(VIEWS) as View[]).map((key) => (
          <Button
            key={key}
            type="button"
            size="sm"
            variant={view === key ? "default" : "outline"}
            aria-pressed={view === key}
            onClick={() => setView(key)}
          >
            {VIEWS[key].label}
          </Button>
        ))}
      </div>

      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}
      {html === null && !error ? (
        <p className="text-sm text-muted-foreground">Generando vista previa…</p>
      ) : null}
      {html !== null ? (
        <div className="flex justify-center overflow-x-auto rounded-md bg-[#f3f4f6] p-2">
          <iframe
            title="Vista previa del correo"
            srcDoc={html}
            sandbox=""
            style={{ width: VIEWS[view].width, maxWidth: "100%" }}
            className="h-[760px] rounded-md border bg-white"
          />
        </div>
      ) : null}
    </div>
  );
}
