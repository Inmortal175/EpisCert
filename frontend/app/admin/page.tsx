import Link from "next/link";
import { getTranslations } from "next-intl/server";

import { DashboardCounters } from "@/components/admin/dashboard-counters";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";

const SECTIONS = [
  { href: "/admin/certificate-types", labelKey: "nav.certificateTypes" },
  { href: "/admin/enrollments", labelKey: "nav.enrollments" },
  { href: "/admin/templates", labelKey: "nav.templates" },
  { href: "/admin/certificates", labelKey: "nav.certificates" },
  { href: "/admin/audit", labelKey: "nav.audit" },
] as const;

export default async function DashboardPage() {
  const t = await getTranslations("Dashboard");
  const tAdmin = await getTranslations("Admin");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          {t("title")}
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">{t("subtitle")}</p>
      </div>

      <DashboardCounters />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {SECTIONS.map((section) => (
          <Link key={section.href} href={section.href} className="block">
            <Card className="h-full transition-colors hover:bg-accent/50">
              <CardHeader>
                <CardTitle className="text-base">
                  {tAdmin(section.labelKey)}
                </CardTitle>
              </CardHeader>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
