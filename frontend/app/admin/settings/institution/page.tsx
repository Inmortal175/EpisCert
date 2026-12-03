"use client";

import { useEffect, useState } from "react";

import { PageHeader } from "@/components/admin/page-header";
import { BrandingSettingsForm } from "@/components/admin/settings/branding-settings-form";
import { CertificateEmailPreview } from "@/components/admin/settings/certificate-email-preview";
import { InstitutionSettingsForm } from "@/components/admin/settings/institution-settings-form";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  retrieveInstitutionSettings,
  type InstitutionSettings,
} from "@/lib/api/resources/institution";

export default function InstitutionSettingsPage() {
  const [initial, setInitial] = useState<InstitutionSettings | null>(null);
  // Borrador en vivo: lo que se ve en la vista previa, aunque aún no esté guardado.
  const [draft, setDraft] = useState<InstitutionSettings | null>(null);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    retrieveInstitutionSettings()
      .then((settings) => {
        setInitial(settings);
        setDraft(settings);
      })
      .catch(() => setLoadError(true));
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Identidad"
        description="Cómo se presenta la entidad en los certificados, los correos y la aplicación."
        breadcrumbs={[
          { label: "Administración", href: "/admin" },
          { label: "Configuración", href: "/admin/settings" },
          { label: "Identidad" },
        ]}
      />

      {loadError ? (
        <p role="alert" className="text-sm text-destructive">
          No se pudo cargar la configuración institucional.
        </p>
      ) : null}

      <section aria-labelledby="texts-title">
        <Card>
          <CardHeader>
            <CardTitle id="texts-title">Textos institucionales</CardTitle>
            <CardDescription>
              Nombre, datos de contacto, autor de los PDF y el texto que reciben los participantes por correo.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {initial ? (
              <InstitutionSettingsForm initial={initial} onChange={setDraft} />
            ) : loadError ? null : (
              <p className="text-sm text-muted-foreground">Cargando…</p>
            )}
          </CardContent>
        </Card>
      </section>

      <section aria-labelledby="email-preview-title">
        <Card>
          <CardHeader>
            <CardTitle id="email-preview-title">Vista previa del correo</CardTitle>
            <CardDescription>
              Así verá el participante el correo de su certificado. Se actualiza mientras escribe; los cambios se guardan solo con «Guardar textos».
            </CardDescription>
          </CardHeader>
          <CardContent>
            {draft ? <CertificateEmailPreview values={draft} /> : null}
          </CardContent>
        </Card>
      </section>

      <section aria-labelledby="visual-identity-title">
        <Card>
          <CardHeader>
            <CardTitle id="visual-identity-title">Identidad visual</CardTitle>
            <CardDescription>
              Color primario y logo. Si no se carga un logo, se usa el logo por defecto del sistema.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <BrandingSettingsForm />
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
