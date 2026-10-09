import { useTranslations } from "next-intl";
import Link from "next/link";

import { PageHeader } from "@/components/admin/page-header";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function AdminSettingsHub() {
  const t = useTranslations("admin.settings");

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
        {/* Email Settings Card */}
        <Link href="/admin/settings/email" className="group">
          <Card className="h-full transition-shadow group-hover:shadow-lg">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <span>✉️</span>
                {t("email_title")}
              </CardTitle>
              <CardDescription>
                {t("email_description")}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                {t("email_details")}
              </p>
            </CardContent>
          </Card>
        </Link>

        {/* Branding Settings Card */}
        <Link href="/admin/settings/branding" className="group">
          <Card className="h-full transition-shadow group-hover:shadow-lg">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <span>🎨</span>
                {t("branding_title")}
              </CardTitle>
              <CardDescription>
                {t("branding_description")}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                {t("branding_details")}
              </p>
            </CardContent>
          </Card>
        </Link>
      </div>
    </div>
  );
}
