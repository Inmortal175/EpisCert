"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { LogOut, Menu } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { useAuth } from "@/lib/auth";
import { AdminNav } from "@/components/admin/admin-nav";
import { getPublicThemeSettings } from "@/lib/api/resources/theme";
import { withBasePath } from "@/lib/config";

interface AdminShellProps {
  children: ReactNode;
}

export function AdminShell({ children }: AdminShellProps) {
  const t = useTranslations("Admin");
  const tCommon = useTranslations("Common");
  const router = useRouter();
  const pathname = usePathname();
  const { user, isLoading, logout } = useAuth();
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [logoUrl, setLogoUrl] = useState<string | null>(null);

  // Carga el logo del tema al montar y de nuevo cuando la identidad cambia (evento "theme:changed").
  useEffect(() => {
    let mounted = true;
    const loadTheme = async () => {
      try {
        const settings = await getPublicThemeSettings();
        if (mounted && settings?.logo_url) {
          setLogoUrl(settings.logo_url);
        }
      } catch {
        // Silently fail, use default logo
      }
    };
    loadTheme();
    window.addEventListener("theme:changed", loadTheme);
    return () => {
      mounted = false;
      window.removeEventListener("theme:changed", loadTheme);
    };
  }, []);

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
              logoUrl ??
              process.env.NEXT_PUBLIC_LOGO_URL ??
              withBasePath("/logo.svg")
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
              <SheetContent className="w-64 p-6">
                <Link href="/admin" className="flex items-center mb-6">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={
                      logoUrl ??
                      process.env.NEXT_PUBLIC_LOGO_URL ??
                      withBasePath("/logo.svg")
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
