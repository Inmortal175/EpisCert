"use client";

// react-konva está fijado en 19.2.0 a propósito: Next 15.5 sirve
// React 19.2.0-canary al cliente, y react-konva 19.3 exige React >= 19.3
// (lanza "react-konva requires React 19.3 or later"). NO actualizar a
// react-konva 19.3+ sin antes subir el React que sirve Next.

import { useTranslations } from "next-intl";
import { useEffect, useState, type ReactNode } from "react";
import { Image as KonvaImage, Layer, Stage } from "react-konva";

import { ErrorState } from "@/components/data/error-state";
import { fetchTemplateVersionPdf } from "@/lib/api/resources";
import { withBasePath } from "@/lib/config";
import { useTemplateEditorStore } from "@/lib/stores/template-editor-store";

const RENDER_SCALE = 2;
const WORKER_FILE = "/pdf.worker.min.mjs";

export function PdfCanvas({
  templateVersionId,
  children,
}: {
  templateVersionId: string;
  children?: ReactNode;
}) {
  const t = useTranslations("Editor");
  const page = useTemplateEditorStore((state) => state.page);
  const zoom = useTemplateEditorStore((state) => state.zoom);
  const pdfSize = useTemplateEditorStore((state) => state.pdfSize);
  const setPdfSize = useTemplateEditorStore((state) => state.setPdfSize);
  const selectNone = useTemplateEditorStore((state) => state.selectNone);

  const [image, setImage] = useState<HTMLCanvasElement | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);

  useEffect(() => {
    let active = true;
    setIsLoading(true);
    setError(null);

    async function renderPage() {
      try {
        const data = await fetchTemplateVersionPdf(templateVersionId);
        const pdfjs = await import("pdfjs-dist");
        pdfjs.GlobalWorkerOptions.workerSrc = withBasePath(WORKER_FILE);

        const document_ = await pdfjs.getDocument({ data }).promise;
        const pdfPage = await document_.getPage(page);

        const viewport = pdfPage.getViewport({ scale: RENDER_SCALE });
        const canvas = document.createElement("canvas");
        canvas.width = viewport.width;
        canvas.height = viewport.height;

        const context = canvas.getContext("2d");
        if (context === null) {
          throw new Error("no-2d-context");
        }
        await pdfPage.render({ canvasContext: context, viewport }).promise;

        if (!active) {
          return;
        }
        const base = pdfPage.getViewport({ scale: 1 });
        setPdfSize({ width: base.width, height: base.height });
        setImage(canvas);
      } catch {
        if (active) {
          setError(t("pdfError"));
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void renderPage();
    return () => {
      active = false;
    };
  }, [templateVersionId, page, reloadToken, setPdfSize, t]);

  if (isLoading) {
    return (
      <p role="status" className="text-sm text-muted-foreground">
        {t("loadingPdf")}
      </p>
    );
  }

  if (error) {
    return (
      <ErrorState message={error} onRetry={() => setReloadToken((n) => n + 1)} />
    );
  }

  if (image === null || pdfSize === null) {
    return null;
  }

  return (
    <Stage
      width={pdfSize.width * zoom}
      height={pdfSize.height * zoom}
      scaleX={zoom}
      scaleY={zoom}
      className="bg-white shadow-[0_22px_45px_-15px_rgba(2,6,23,0.45)] ring-1 ring-black/10"
      onClick={(event) => {
        if (event.target === event.target.getStage()) {
          selectNone();
        }
      }}
    >
      <Layer>
        <KonvaImage
          image={image}
          x={0}
          y={0}
          width={pdfSize.width}
          height={pdfSize.height}
        />
        {children}
      </Layer>
    </Stage>
  );
}
