"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import {
  Award,
  Building2,
  FileSignature,
  GraduationCap,
  LayoutDashboard,
  LayoutTemplate,
  ScrollText,
  Settings,
  Tags,
  type LucideIcon,
} from "lucide-react";

import { cn } from "@/lib/utils";

export const NAV_ITEMS: { href: string; labelKey: string; Icon: LucideIcon }[] = [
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
  { href: "/admin/signing", labelKey: "nav.signing", Icon: FileSignature },
  { href: "/admin/audit", labelKey: "nav.audit", Icon: ScrollText },
  { href: "/admin/settings", labelKey: "nav.settings", Icon: Settings },
  {
    href: "/admin/settings/institution",
    labelKey: "nav.institution",
    Icon: Building2,
  },
];

interface AdminNavProps {
  pathname: string;
  onNavigate?: () => void; // Callback para cerrar drawer en mobile
}

export function AdminNav({ pathname, onNavigate }: AdminNavProps) {
  const t = useTranslations("Admin");

  return (
    <nav className="flex flex-col gap-1">
      {NAV_ITEMS.map(({ href, labelKey, Icon }) => {
        const isActive = pathname === href;
        return (
          <Link
            key={href}
            href={href}
            className={cn(
              "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors hover:bg-accent hover:text-accent-foreground",
              isActive && "bg-accent text-accent-foreground"
            )}
            onClick={onNavigate}
          >
            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            {t(labelKey)}
          </Link>
        );
      })}
    </nav>
  );
}
