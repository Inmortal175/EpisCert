"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { Download, Upload } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LoadingState } from "@/components/data/loading-state";
import { ErrorState } from "@/components/data/error-state";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  enrollmentErrorsCsvUrl,
  enrollmentTemplateUrl,
  listFieldDefinitions,
  uploadEnrollmentExcel,
  type IngestionReport,
} from "@/lib/api/resources";

interface MappingRow {
  column: string;
  fieldKey: string;
}

interface ExcelUploadFormProps {
  enrollmentId: string;
  certificateTypeId: string;
}

const COLUMNS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");

export function ExcelUploadForm({
  enrollmentId,
  certificateTypeId,
}: ExcelUploadFormProps) {
  const t = useTranslations("Enrollments.upload");
  const fields = useApiQuery(`fields:${certificateTypeId}`, () =>
    listFieldDefinitions(certificateTypeId),
  );
  const upload = useApiMutation(uploadEnrollmentExcel);

  const [file, setFile] = useState<File | null>(null);
  const [mapping, setMapping] = useState<MappingRow[]>([]);
  const [report, setReport] = useState<IngestionReport | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);

  useEffect(() => {
    const definitions = fields.data;
    if (!definitions) return;
    setMapping((current) =>
      current.length > 0
        ? current
        : definitions.map((field, index) => ({
            column: COLUMNS[index] ?? "A",
            fieldKey: field.key,
          })),
    );
  }, [fields.data]);

  const addRow = () =>
    setMapping((current) => [
      ...current,
      { column: COLUMNS[current.length] ?? "A", fieldKey: "" },
    ]);

  const removeRow = (index: number) =>
    setMapping((current) => current.filter((_, i) => i !== index));

  const updateRow = (index: number, patch: Partial<MappingRow>) =>
    setMapping((current) =>
      current.map((row, i) => (i === index ? { ...row, ...patch } : row)),
    );

  const handleSubmit = async () => {
    if (!file) {
      setFileError(t("selectFile"));
      return;
    }
    setFileError(null);
    const mappingObject: Record<string, string> = {};
    for (const row of mapping) {
      if (row.fieldKey) mappingObject[row.column.toUpperCase()] = row.fieldKey;
    }
    try {
      const result = await upload.mutate(enrollmentId, file, mappingObject);
      setReport(result);
    } catch {
      setReport(null);
    }
  };

  if (fields.isLoading) return <LoadingState />;
  if (fields.error) {
    return <ErrorState message={fields.error} onRetry={fields.refetch} />;
  }
  if ((fields.data ?? []).length === 0) {
    return (
      <Alert>
        <AlertDescription>
          {t("noFields")}{" "}
          <Link
            href="/admin/certificate-types"
            className="font-medium underline underline-offset-2"
          >
            {t("defineFields")}
          </Link>
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>{t("mapping")}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex justify-end">
            <Button asChild variant="outline" size="sm">
              <a href={enrollmentTemplateUrl(enrollmentId)} download>
                <Download className="mr-2 h-4 w-4" />
                {t("downloadTemplate")}
              </a>
            </Button>
          </div>

          <div className="space-y-1">
            <Label htmlFor="excel-file">{t("file")}</Label>
            <Input
              id="excel-file"
              type="file"
              accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
          </div>

          <div className="space-y-2">
            {mapping.map((row, index) => (
              <div key={index} className="flex items-end gap-2">
                <div className="w-24 space-y-1">
                  <Label htmlFor={`column-${index}`}>{t("column")}</Label>
                  <Input
                    id={`column-${index}`}
                    value={row.column}
                    maxLength={2}
                    onChange={(event) =>
                      updateRow(index, { column: event.target.value })
                    }
                  />
                </div>
                <div className="flex-1 space-y-1">
                  <Label htmlFor={`field-${index}`}>{t("field")}</Label>
                  <select
                    id={`field-${index}`}
                    className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm"
                    value={row.fieldKey}
                    onChange={(event) =>
                      updateRow(index, { fieldKey: event.target.value })
                    }
                  >
                    <option value="">{t("selectField")}</option>
                    {(fields.data ?? []).map((field) => (
                      <option key={field.id} value={field.key}>
                        {field.label}
                      </option>
                    ))}
                  </select>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => removeRow(index)}
                >
                  {t("removeMapping")}
                </Button>
              </div>
            ))}
            <Button type="button" variant="outline" size="sm" onClick={addRow}>
              {t("addMapping")}
            </Button>
          </div>

          {fileError ? (
            <Alert variant="destructive">
              <AlertDescription>{fileError}</AlertDescription>
            </Alert>
          ) : null}
          {upload.error ? (
            <Alert variant="destructive">
              <AlertDescription>{upload.error}</AlertDescription>
            </Alert>
          ) : null}

          <Button onClick={handleSubmit} disabled={upload.isLoading}>
            <Upload className="mr-2 h-4 w-4" />
            {upload.isLoading ? t("processing") : t("submit")}
          </Button>
        </CardContent>
      </Card>

      {report ? (
        <Card>
          <CardHeader>
            <CardTitle>{t("resultTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <div>
                <dt className="text-xs text-muted-foreground">{t("total")}</dt>
                <dd className="text-2xl tabular-nums">{report.total_rows}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">{t("ok")}</dt>
                <dd className="text-2xl tabular-nums">{report.ok_rows}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">{t("errors")}</dt>
                <dd className="text-2xl tabular-nums">{report.error_rows}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">{t("skipped")}</dt>
                <dd className="text-2xl tabular-nums">
                  {report.skipped_rows ?? 0}
                </dd>
              </div>
            </dl>
            {report.email_changes?.length ? (
              <Alert>
                <AlertDescription>
                  <p className="font-medium">
                    {t("emailChanges", { count: report.email_changes.length })}
                  </p>
                  <ul className="mt-2 max-h-40 list-disc overflow-y-auto pl-4">
                    {report.email_changes.map((change) => (
                      <li key={change.source_row} className="break-all">
                        {t("emailChange", {
                          name: change.full_name,
                          dni: change.dni,
                          previous: change.previous || t("noEmail"),
                          next: change.new,
                        })}
                      </li>
                    ))}
                  </ul>
                </AlertDescription>
              </Alert>
            ) : null}
            {report.errors_csv_url ? (
              <Button asChild variant="outline" size="sm">
                <a
                  href={enrollmentErrorsCsvUrl(
                    enrollmentId,
                    report.batch_id,
                  )}
                  download
                >
                  <Download className="mr-2 h-4 w-4" />
                  {t("downloadErrors")}
                </a>
              </Button>
            ) : null}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
