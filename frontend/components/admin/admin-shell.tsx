"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import {
  Award,
  GraduationCap,
  LayoutDashboard,
  LayoutTemplate,
  LogOut,
  ScrollText,
  Settings,
  Tags,
  type LucideIcon,
} from "lucide-react";
import { useEffect, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
import { getPublicThemeSettings } from "@/lib/api/resources/theme";

const NAV_ITEMS: { href: string; labelKey: string; Icon: LucideIcon }[] = [
  { href: "/admin", labelKey: "nav.dashboard", Icon: LayoutDashboard },
  {
    href: "/admin/certificate-types",
    labelKey: "nav.certificateTypes",
    Icon: Tags,
  },
  {
    href: "/admin/enrollments",
    labelKey: "nav.enrollments",
    Icon: GraduationCap,
  },
  { href: "/admin/templates", labelKey: "nav.templates", Icon: LayoutTemplate },
  { href: "/admin/certificates", labelKey: "nav.certificates", Icon: Award },
  { href: "/admin/audit", labelKey: "nav.audit", Icon: ScrollText },
  { href: "/admin/settings", labelKey: "nav.settings", Icon: Settings },
];

export function AdminShell({ children }: { children: ReactNode }) {
  const t = useTranslations("Admin");
  const tCommon = useTranslations("Common");
  const router = useRouter();
  const pathname = usePathname();
  const { user, isLoading, logout } = useAuth();

  // Fetchear el logo del tema
  const { data: themeSettings } = useQuery({
    queryKey: ["public-theme-settings"],
    queryFn: () => getPublicThemeSettings(),
  });

  useEffect(() => {
    if (!isLoading && user === null) {
      router.replace("/login");
    }
  }, [isLoading, user, router]);

  if (isLoading || user === null) {
    return (
      <div
        role="status"
        className="flex min-h-screen items-center justify-center text-muted-foreground"
      >
        {t("loadingSession")}
      </div>
    );
  }

  async function handleLogout() {
    await logout();
    router.replace("/login");
  }

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-64 shrink-0 border-r bg-muted/30 p-4 md:block">
        <Link href="/admin" className="flex items-center px-2">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={
              themeSettings?.logo_url ??
              process.env.NEXT_PUBLIC_LOGO_URL ??
              "/logo.svg"
            }
            alt={tCommon("appName")}
            data-testid="brand-logo"
            className="h-12 w-auto"
          />
        </Link>
        <nav className="mt-4 flex flex-col gap-1">
          {NAV_ITEMS.map(({ href, labelKey, Icon }) => {
            const isActive = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors hover:bg-accent hover:text-accent-foreground",
                  isActive && "bg-accent text-accent-foreground",
                )}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                {t(labelKey)}
              </Link>
            );
          })}
        </nav>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b px-6 py-3">
          <span className="text-sm text-muted-foreground">
            {t("signedInAs", { username: user.username })}
          </span>
          <Button variant="outline" size="sm" onClick={handleLogout}>
            <LogOut className="h-4 w-4" />
            {t("logout")}
          </Button>
        </header>

        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
