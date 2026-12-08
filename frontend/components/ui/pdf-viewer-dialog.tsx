"use client";

import { useTranslations } from "next-intl";
import { Download } from "lucide-react";
import type { PDFDocumentProxy } from "pdfjs-dist";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { withBasePath } from "@/lib/config";

const WORKER_FILE = "/pdf.worker.min.mjs";
const RENDER_SCALE = 1.5;

export function PdfViewerDialog({
  open,
  onOpenChange,
  src,
  title = "PDF",
  fileName = "documento.pdf",
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  src: ArrayBuffer;
  title?: string;
  fileName?: string;
}) {
  const t = useTranslations("Editor");
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const documentRef = useRef<PDFDocumentProxy | null>(null);
  const [numPages, setNumPages] = useState(0);
  const [page, setPage] = useState(1);
  const [zoom, setZoom] = useState(1);

  useEffect(() => {
    if (!open) {
      return;
    }
    let active = true;

    async function load() {
      const pdfjs = await import("pdfjs-dist");
      pdfjs.GlobalWorkerOptions.workerSrc = withBasePath(WORKER_FILE);
      // pdfjs transfiere (detach) el ArrayBuffer al worker. Se pasa una copia
      // para preservar `src` (reabrir el diálogo / descargar seguirían
      // funcionando; evita DataCloneError "ArrayBuffer is already detached").
      const data = new Uint8Array(src.slice(0));
      const document = await pdfjs.getDocument({ data }).promise;
      if (!active) {
        return;
      }
      documentRef.current = document;
      setNumPages(document.numPages);
      setPage(1);
      setZoom(1);
    }

    void load();
    return () => {
      active = false;
    };
  }, [open, src]);

  useEffect(() => {
    if (!open || numPages === 0) {
      return;
    }
    let active = true;

    async function renderPage() {
      const document = documentRef.current;
      const canvas = canvasRef.current;
      if (!document || !canvas) {
        return;
      }
      const pdfPage = await document.getPage(page);
      const viewport = pdfPage.getViewport({ scale: RENDER_SCALE * zoom });
      if (!active) {
        return;
      }
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      const context = canvas.getContext("2d");
      if (!context) {
        return;
      }
      await pdfPage.render({ canvasContext: context, viewport }).promise;
    }

    void renderPage();
    return () => {
      active = false;
    };
  }, [open, numPages, page, zoom]);

  function handleDownload() {
    const url = URL.createObjectURL(new Blob([src], { type: "application/pdf" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = fileName;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
        </DialogHeader>

        <div className="max-h-[70vh] overflow-auto rounded border">
          <canvas ref={canvasRef} data-testid="pdf-viewer-canvas" />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setZoom((value) => Math.min(3, value + 0.2))}
          >
            {t("zoomIn")}
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setZoom((value) => Math.max(0.4, value - 0.2))}
          >
            {t("zoomOut")}
          </Button>

          {numPages > 1 ? (
            <>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((value) => value - 1)}
              >
                {t("prevPage")}
              </Button>
              <span className="text-sm text-muted-foreground">
                {t("pageOf", { page, total: numPages })}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={page >= numPages}
                onClick={() => setPage((value) => value + 1)}
              >
                {t("nextPage")}
              </Button>
            </>
          ) : null}

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleDownload}
          >
            <Download className="h-4 w-4" />
            {t("download")}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
