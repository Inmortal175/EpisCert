"use client";

import { useState, type FormEvent } from "react";

import { FormField } from "@/components/forms/form-field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  updateInstitutionSettings,
  type InstitutionSettings,
} from "@/lib/api/resources/institution";

type Props = {
  initial: InstitutionSettings;
  /** Avisa al padre con el borrador actual (la vista previa del correo lo usa). */
  onChange?: (values: InstitutionSettings) => void;
};

const textareaClass =
  "flex min-h-[120px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:opacity-50";

export function InstitutionSettingsForm({ initial, onChange }: Props) {
  const [values, setValues] = useState<InstitutionSettings>(initial);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  const update = (next: InstitutionSettings) => {
    setValues(next);
    onChange?.(next);
  };

  const field =
    (key: keyof InstitutionSettings) =>
    (e: { target: { value: string } }) => {
      setSaved(false);
      update({ ...values, [key]: e.target.value });
    };

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setSaved(false);
    setIsSaving(true);
    try {
      update(await updateInstitutionSettings(values));
      setSaved(true);
    } catch (err) {
      // El error de la API trae problem.detail (texto en español del backend).
      setError(err instanceof Error ? err.message : "No se pudo guardar la configuración.");
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="max-w-2xl space-y-5" noValidate>
      <FormField id="entity-name" label="Nombre de la entidad">
        <Input
          id="entity-name"
          value={values.entity_name ?? ""}
          onChange={field("entity_name")}
          maxLength={150}
        />
        <p className="text-xs text-muted-foreground">Vacío: se usa el nombre por defecto del sistema.</p>
      </FormField>

      <FormField id="pdf-author" label="Autor de los PDF">
        <Input
          id="pdf-author"
          value={values.pdf_author ?? ""}
          onChange={field("pdf_author")}
          maxLength={120}
        />
        <p className="text-xs text-muted-foreground">Figura como autor en los metadatos de cada certificado.</p>
      </FormField>

      <FormField id="contact-email" label="Correo de contacto">
        <Input
          id="contact-email"
          type="email"
          value={values.contact_email ?? ""}
          onChange={field("contact_email")}
          maxLength={254}
        />
        <p className="text-xs text-muted-foreground">Aparece en el pie de los correos de certificado.</p>
      </FormField>

      <FormField id="contact-phone" label="Teléfono">
        <Input
          id="contact-phone"
          type="tel"
          value={values.contact_phone ?? ""}
          onChange={field("contact_phone")}
          maxLength={30}
        />
      </FormField>

      <FormField id="website" label="Sitio web">
        <Input
          id="website"
          type="url"
          placeholder="https://"
          value={values.website ?? ""}
          onChange={field("website")}
          maxLength={200}
        />
      </FormField>

      <FormField id="address" label="Dirección">
        <Input
          id="address"
          value={values.address ?? ""}
          onChange={field("address")}
          maxLength={200}
        />
      </FormField>

      <FormField id="email-subject" label="Asunto del correo">
        <Input
          id="email-subject"
          value={values.certificate_email_subject}
          onChange={field("certificate_email_subject")}
          maxLength={150}
        />
      </FormField>

      <FormField id="email-body" label="Cuerpo del correo">
        <textarea
          id="email-body"
          className={textareaClass}
          value={values.certificate_email_body}
          onChange={field("certificate_email_body")}
          maxLength={2000}
          rows={5}
        />
        <p className="text-xs text-muted-foreground">
          Debe incluir <code>{"{verification_url}"}</code>. También puede usar{" "}
          <code>{"{entity_name}"}</code> y <code>{"{full_name}"}</code>.
        </p>
      </FormField>

      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}
      {saved ? (
        <p role="status" className="text-sm text-emerald-700">
          Textos guardados.
        </p>
      ) : null}

      <Button type="submit" disabled={isSaving}>
        {isSaving ? "Guardando…" : "Guardar textos"}
      </Button>
    </form>
  );
}
