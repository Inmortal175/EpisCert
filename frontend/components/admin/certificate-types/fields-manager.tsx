"use client";

import { useState, type FormEvent } from "react";
import { useTranslations } from "next-intl";
import { Pencil, Plus, Trash2, Wand2 } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { LoadingState } from "@/components/data/loading-state";
import { ErrorState } from "@/components/data/error-state";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  createFieldDefinition,
  deleteFieldDefinition,
  listFieldDefinitions,
  updateFieldDefinition,
  type FieldDefinition,
  type FieldDefinitionWrite,
} from "@/lib/api/resources";

const SOURCES = ["person", "enrollment", "system", "literal"] as const;
const DATA_TYPES = ["text", "number", "date", "bool"] as const;

const BASE_FIELDS: FieldDefinitionWrite[] = [
  {
    key: "dni",
    label: "DNI",
    source: "person",
    source_path: "dni",
    data_type: "text",
    required: true,
  },
  {
    key: "nombre",
    label: "Nombre",
    source: "person",
    source_path: "full_name",
    data_type: "text",
    required: true,
  },
  {
    key: "email",
    label: "Email",
    source: "person",
    source_path: "email",
    data_type: "text",
    required: false,
  },
];

const EMPTY: FieldDefinitionWrite = {
  key: "",
  label: "",
  source: "person",
  source_path: "",
  data_type: "text",
  required: false,
};

export function FieldsManager({
  certificateTypeId,
}: {
  certificateTypeId: string;
}) {
  const t = useTranslations("CertificateTypes.fields");
  const fields = useApiQuery(`fields:${certificateTypeId}`, () =>
    listFieldDefinitions(certificateTypeId),
  );
  const create = useApiMutation(createFieldDefinition);
  const updateField = useApiMutation(
    (fieldId: string, body: FieldDefinitionWrite) =>
      updateFieldDefinition(certificateTypeId, fieldId, body),
  );
  const removeField = useApiMutation((fieldId: string) =>
    deleteFieldDefinition(certificateTypeId, fieldId),
  );
  const [form, setForm] = useState<FieldDefinitionWrite>({ ...EMPTY });
  const [editing, setEditing] = useState<string | null>(null);

  const update = (patch: Partial<FieldDefinitionWrite>) =>
    setForm((current) => ({ ...current, ...patch }));

  const add = async (body: FieldDefinitionWrite) => {
    try {
      await create.mutate(certificateTypeId, body);
      fields.refetch();
      return true;
    } catch {
      return false;
    }
  };

  const startEdit = (field: FieldDefinition) => {
    setEditing(field.id);
    setForm({
      key: field.key,
      label: field.label,
      source: field.source,
      source_path: field.source_path,
      data_type: field.data_type,
      required: field.required,
    });
  };

  const cancelEdit = () => {
    setEditing(null);
    setForm({ ...EMPTY });
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (editing) {
      try {
        await updateField.mutate(editing, form);
        fields.refetch();
        cancelEdit();
      } catch {
        // error mostrado abajo
      }
      return;
    }
    const ok = await add(form);
    if (ok) setForm({ ...EMPTY });
  };

  const addBaseFields = async () => {
    for (const field of BASE_FIELDS) {
      await add(field);
    }
  };

  if (fields.isLoading) return <LoadingState />;
  if (fields.error) {
    return <ErrorState message={fields.error} onRetry={fields.refetch} />;
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{t("title")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted-foreground">{t("description")}</p>

        <div className="flex justify-end">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={addBaseFields}
            disabled={create.isLoading}
          >
            <Wand2 className="mr-2 h-4 w-4" />
            {t("addBase")}
          </Button>
        </div>

        {(fields.data ?? []).length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("empty")}</p>
        ) : (
          <ul className="divide-y rounded-md border">
            {(fields.data ?? []).map((field) => (
              <li
                key={field.id}
                className="flex items-center justify-between gap-2 px-3 py-2 text-sm"
              >
                <span className="truncate">
                  <span className="font-medium">{field.label || field.key}</span>{" "}
                  <span className="font-mono text-xs text-muted-foreground">
                    {field.key}
                  </span>
                </span>
                <span className="flex items-center gap-2">
                  <Badge variant="secondary">{field.source}</Badge>
                  {field.required ? (
                    <Badge variant="outline">{t("required")}</Badge>
                  ) : null}
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={t("edit")}
                    onClick={() => startEdit(field)}
                  >
                    <Pencil className="h-4 w-4" />
                  </Button>
                  <ConfirmDialog
                    destructive
                    trigger={
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        aria-label={t("delete")}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    }
                    title={t("deleteTitle")}
                    description={t("deleteDescription", {
                      name: field.label || field.key,
                    })}
                    confirmLabel={t("delete")}
                    isPending={removeField.isLoading}
                    onConfirm={async () => {
                      try {
                        await removeField.mutate(field.id);
                        fields.refetch();
                      } catch {
                        // error mostrado abajo
                      }
                    }}
                  />
                </span>
              </li>
            ))}
          </ul>
        )}

        {create.error ?? updateField.error ?? removeField.error ? (
          <Alert variant="destructive">
            <AlertDescription>
              {create.error ?? updateField.error ?? removeField.error}
            </AlertDescription>
          </Alert>
        ) : null}

        <form className="space-y-3" onSubmit={handleSubmit} noValidate>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <Label htmlFor="field-key">{t("key")}</Label>
              <Input
                id="field-key"
                value={form.key}
                onChange={(event) => update({ key: event.target.value })}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="field-label">{t("label")}</Label>
              <Input
                id="field-label"
                value={form.label}
                onChange={(event) => update({ label: event.target.value })}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="field-source">{t("source")}</Label>
              <select
                id="field-source"
                className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm"
                value={form.source}
                onChange={(event) =>
                  update({
                    source: event.target.value as FieldDefinitionWrite["source"],
                  })
                }
              >
                {SOURCES.map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1">
              <Label htmlFor="field-source-path">{t("sourcePath")}</Label>
              <Input
                id="field-source-path"
                value={form.source_path ?? ""}
                onChange={(event) => update({ source_path: event.target.value })}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="field-data-type">{t("dataType")}</Label>
              <select
                id="field-data-type"
                className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm"
                value={form.data_type}
                onChange={(event) =>
                  update({
                    data_type: event.target
                      .value as FieldDefinitionWrite["data_type"],
                  })
                }
              >
                {DATA_TYPES.map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-center gap-2 pt-6">
              <input
                id="field-required"
                type="checkbox"
                className="h-4 w-4 rounded border-input"
                checked={form.required ?? false}
                onChange={(event) => update({ required: event.target.checked })}
              />
              <Label htmlFor="field-required">{t("requiredField")}</Label>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button
              type="submit"
              disabled={create.isLoading || updateField.isLoading}
            >
              <Plus className="mr-2 h-4 w-4" />
              {editing ? t("save") : t("addField")}
            </Button>
            {editing ? (
              <Button type="button" variant="outline" onClick={cancelEdit}>
                {t("cancel")}
              </Button>
            ) : null}
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
