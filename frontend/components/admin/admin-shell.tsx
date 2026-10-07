"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { useEffect, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth";

const NAV_ITEMS = [
  { href: "/admin", labelKey: "nav.dashboard" },
  { href: "/admin/certificate-types", labelKey: "nav.certificateTypes" },
  { href: "/admin/enrollments", labelKey: "nav.enrollments" },
  { href: "/admin/templates", labelKey: "nav.templates" },
  { href: "/admin/certificates", labelKey: "nav.certificates" },
  { href: "/admin/audit", labelKey: "nav.audit" },
  { href: "/admin/settings/email", labelKey: "nav.settings" },
] as const;

export function AdminShell({ children }: { children: ReactNode }) {
  const t = useTranslations("Admin");
  const tCommon = useTranslations("Common");
  const router = useRouter();
  const pathname = usePathname();
  const { user, isLoading, logout } = useAuth();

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
            src={process.env.NEXT_PUBLIC_LOGO_URL ?? "/logo.svg"}
            alt={tCommon("appName")}
            data-testid="brand-logo"
            className="h-12 w-auto"
          />
        </Link>
        <nav className="mt-4 flex flex-col gap-1">
          {NAV_ITEMS.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "rounded-md px-3 py-2 text-sm transition-colors hover:bg-accent hover:text-accent-foreground",
                  isActive && "bg-accent text-accent-foreground",
                )}
              >
                {t(item.labelKey)}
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
            {t("logout")}
          </Button>
        </header>

        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
