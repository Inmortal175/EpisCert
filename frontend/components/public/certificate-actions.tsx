"use client";

import { useTranslations } from "next-intl";
import { Download, Eye } from "lucide-react";
import { useState } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { PdfViewerDialog } from "@/components/ui/pdf-viewer-dialog";
import { fetchPublicCertificatePdf } from "@/lib/api/resources";

/**
 * Acciones del interesado sobre un certificado por token (RF-15, RN-15.3):
 * ver en un modal y descargar. Reutilizable en la búsqueda y en la
 * verificación por QR. No requiere sesión de administrador.
 */
export function CertificateActions({
  token,
  viewLabel,
  downloadLabel,
  size = "sm",
  variant = "outline",
}: {
  token: string;
  viewLabel: string;
  downloadLabel: string;
  size?: "sm" | "default";
  variant?: "default" | "outline" | "secondary" | "ghost";
}) {
  const t = useTranslations("VerifyToken");
  const [pdf, setPdf] = useState<ArrayBuffer | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadPdf(): Promise<ArrayBuffer | null> {
    if (pdf) {
      return pdf;
    }
    setIsLoading(true);
    setError(null);
    try {
      const buffer = await fetchPublicCertificatePdf(token);
      setPdf(buffer);
      return buffer;
    } catch {
      setError(t("downloadError"));
      return null;
    } finally {
      setIsLoading(false);
    }
  }

  async function handleView() {
    const buffer = await loadPdf();
    if (buffer) {
      setIsOpen(true);
    }
  }

  async function handleDownload() {
    const buffer = await loadPdf();
    if (!buffer) {
      return;
    }
    const url = URL.createObjectURL(
      new Blob([buffer], { type: "application/pdf" }),
    );
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "certificado.pdf";
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          size={size}
          variant={variant}
          disabled={isLoading}
          onClick={handleView}
        >
          <Eye className="h-4 w-4" />
          {viewLabel}
        </Button>
        <Button type="button" size={size} disabled={isLoading} onClick={handleDownload}>
          <Download className="h-4 w-4" />
          {downloadLabel}
        </Button>
      </div>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      {pdf ? (
        <PdfViewerDialog
          open={isOpen}
          onOpenChange={setIsOpen}
          src={pdf}
          title={t("title")}
          fileName="certificado.pdf"
        />
      ) : null}
    </div>
  );
}
