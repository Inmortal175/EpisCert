import { useTranslations } from "next-intl";

import { PageHeader } from "@/components/admin/page-header";
import { BrandingSettingsForm } from "@/components/admin/settings/branding-settings-form";

export default function AdminBrandingSettingsPage() {
  const t = useTranslations("admin.settings.branding");

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("page_title")}
        description={t("page_description")}
        breadcrumbs={[
          { label: "Administración", href: "/admin" },
          { label: "Configuración", href: "/admin/settings" },
          { label: t("page_title") },
        ]}
      />

      <div className="max-w-2xl">
        <BrandingSettingsForm />
      </div>
    </div>
  );
}
