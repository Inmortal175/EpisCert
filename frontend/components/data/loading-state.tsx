import { useTranslations } from "next-intl";

import { Skeleton } from "@/components/ui/skeleton";

export function LoadingState({ rows = 3 }: { rows?: number }) {
  const t = useTranslations("DataTable");

  return (
    <div role="status" aria-label={t("loading")} className="space-y-2">
      {Array.from({ length: rows }).map((_, index) => (
        <Skeleton key={index} className="h-10 w-full" />
      ))}
    </div>
  );
}
