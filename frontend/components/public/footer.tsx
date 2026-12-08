"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { retrievePublicInstitution } from "@/lib/api/resources/institution";
import { DEFAULT_ENTITY_NAME } from "@/lib/public/institution";

// Enlace con área táctil ≥ 44px (RNF de accesibilidad) y foco visible
const linkClass =
  "inline-flex min-h-[44px] items-center rounded-sm underline-offset-4 hover:text-foreground hover:underline focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring";

export function Footer() {
  const t = useTranslations("Footer");
  const year = new Date().getFullYear();
  const [entityName, setEntityName] = useState(DEFAULT_ENTITY_NAME);

  // RN-25.19: nombre público de la entidad; ante un fallo queda el default.
  useEffect(() => {
    let active = true;
    retrievePublicInstitution()
      .then((data) => {
        if (active && data?.entity_name) {
          setEntityName(data.entity_name);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  return (
    <footer className="border-t bg-background px-4 py-8 text-sm text-muted-foreground sm:px-6">
      <div className="mx-auto flex max-w-5xl flex-col gap-6 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1 text-center md:text-left">
          <p className="font-medium text-foreground">{entityName}</p>
          <p>{t("description")}</p>
        </div>

        <nav aria-label={t("navLabel")}>
          <ul className="flex flex-wrap justify-center gap-x-6 gap-y-2 md:justify-end">
            <li>
              <Link href="/" className={linkClass}>
                {t("searchLink")}
              </Link>
            </li>
            <li>
              <Link href="/admin" className={linkClass}>
                {t("adminLink")}
              </Link>
            </li>
          </ul>
        </nav>
      </div>

      <p className="mx-auto mt-6 max-w-5xl border-t pt-4 text-center text-xs">
        {t("copyright", { year, name: entityName })}
      </p>
    </footer>
  );
}
