"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";

export function Footer() {
  const t = useTranslations("Footer");

  return (
    <footer className="border-t px-6 py-4 text-center text-sm text-muted-foreground">
      <p>{t("rights")}</p>
      <Link
        href="/admin"
        className="mt-1 inline-block underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
      >
        {t("adminLink")}
      </Link>
    </footer>
  );
}
