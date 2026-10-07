"use client";

import { useTranslations } from "next-intl";

import { PageHeader } from "@/components/admin/page-header";
import { EmailSettingsForm } from "@/components/admin/settings/email-settings-form";

export default function EmailSettingsPage() {
  const t = useTranslations("Emails");

  return (
    <div className="space-y-6">
      <PageHeader
        title={t("settingsTitle")}
        description={t("settingsDescription")}
      />
      <EmailSettingsForm />
    </div>
  );
}
