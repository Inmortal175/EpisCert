import { useTranslations } from "next-intl";
import Link from "next/link";

import { PageHeader } from "@/components/admin/page-header";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminSettingsHub() {
  const t = useTranslations("AdminSettings");

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("title")}
        breadcrumbs={[
          { label: "Administración", href: "/admin" },
          { label: t("title") },
        ]}
      />

      <div className="grid gap-4 md:grid-cols-2">
        <Link href="/admin/settings/email" className="group">
          <Card className="h-full transition-shadow group-hover:shadow-lg">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <span>✉️</span>
                {t("email_title")}
              </CardTitle>
              <CardDescription>{t("email_description")}</CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">{t("email_details")}</p>
            </CardContent>
          </Card>
        </Link>

        {/* Una sola entrada de identidad: nombre, textos, colores y logo (RF-24, RF-25). */}
        <Link href="/admin/settings/institution" className="group">
          <Card className="h-full transition-shadow group-hover:shadow-lg">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <span>🏛️</span>
                Identidad
              </CardTitle>
              <CardDescription>
                Nombre de la entidad, autor de los PDF, textos del correo, colores y logo.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                Lo que aparece en los certificados y en los correos que reciben los participantes.
              </p>
            </CardContent>
          </Card>
        </Link>
      </div>
    </div>
  );
}
