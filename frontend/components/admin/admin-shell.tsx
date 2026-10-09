"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { LogOut, Menu } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { useAuth } from "@/lib/auth";
import { getPublicThemeSettings } from "@/lib/api/resources/theme";
import { AdminNav } from "@/components/admin/admin-nav";

export function AdminShell({ children }: { children: ReactNode }) {
  const t = useTranslations("Admin");
  const tCommon = useTranslations("Common");
  const router = useRouter();
  const pathname = usePathname();
  const { user, isLoading, logout } = useAuth();
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);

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
      {/* Desktop sidebar */}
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
        <div className="mt-4">
          <AdminNav pathname={pathname} />
        </div>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b px-6 py-3">
          <div className="flex items-center gap-3">
            {/* Mobile hamburger button */}
            <Sheet open={isDrawerOpen} onOpenChange={setIsDrawerOpen}>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" className="md:hidden">
                  <Menu className="h-5 w-5" />
                  <span className="sr-only">Abrir navegación</span>
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-64 p-6">
                <Link href="/admin" className="flex items-center mb-6">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={
                      themeSettings?.logo_url ??
                      process.env.NEXT_PUBLIC_LOGO_URL ??
                      "/logo.svg"
                    }
                    alt={tCommon("appName")}
                    className="h-12 w-auto"
                  />
                </Link>
                <AdminNav
                  pathname={pathname}
                  onNavigate={() => setIsDrawerOpen(false)}
                />
              </SheetContent>
            </Sheet>

            <span className="text-sm text-muted-foreground hidden sm:inline">
              {t("signedInAs", { username: user.username })}
            </span>
          </div>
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
