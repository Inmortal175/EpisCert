"use client";

import { useTranslations } from "next-intl";
import { Download } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useApiQuery } from "@/lib/api/hooks";
import {
  enrollmentTemplateUrl,
  listFieldDefinitions,
} from "@/lib/api/resources";

interface TemplateDownloadButtonProps {
  enrollmentId: string;
  certificateTypeId: string;
}

/**
 * Descarga de la plantilla XLSX. Si el tipo no tiene campos definidos,
 * se deshabilita y explica por qué (no se descarga un archivo vacío).
 */
export function TemplateDownloadButton({
  enrollmentId,
  certificateTypeId,
}: TemplateDownloadButtonProps) {
  const t = useTranslations("Enrollments.upload");
  const fields = useApiQuery(`fields:${certificateTypeId}`, () =>
    listFieldDefinitions(certificateTypeId),
  );

  if (fields.isLoading || !fields.data) {
    return (
      <Button variant="outline" size="sm" disabled>
        <Download className="mr-2 h-4 w-4" />
        {t("downloadTemplate")}
      </Button>
    );
  }

  if (fields.data.length === 0) {
    return (
      <Button
        variant="outline"
        size="sm"
        disabled
        title={t("downloadTemplateNoFields")}
      >
        <Download className="mr-2 h-4 w-4" />
        {t("downloadTemplate")}
      </Button>
    );
  }

  return (
    <Button asChild variant="outline" size="sm">
      <a href={enrollmentTemplateUrl(enrollmentId)} download>
        <Download className="mr-2 h-4 w-4" />
        {t("downloadTemplate")}
      </a>
    </Button>
  );
}
