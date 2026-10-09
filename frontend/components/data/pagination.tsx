"use client";

import { useTranslations } from "next-intl";

import { Button } from "@/components/ui/button";

export const PAGE_SIZE_OPTIONS = [5, 10, 15, 20, 100] as const;

export function Pagination({
  page,
  totalPages,
  onPageChange,
  pageSize,
  onPageSizeChange,
  pageSizeOptions = PAGE_SIZE_OPTIONS,
}: {
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  pageSize?: number;
  onPageSizeChange?: (pageSize: number) => void;
  pageSizeOptions?: readonly number[];
}) {
  const t = useTranslations("DataTable");
  const safeTotal = Math.max(totalPages, 1);
  const showSizeSelector = pageSize !== undefined && onPageSizeChange !== undefined;

  return (
    <div className="flex flex-col gap-3 pt-4 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex flex-wrap items-center gap-3">
        {showSizeSelector ? (
          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">{t("pageSize")}</span>
            <select
              aria-label={t("pageSize")}
              className="h-9 rounded-md border border-input bg-transparent px-2 text-sm"
              value={pageSize}
              onChange={(event) => onPageSizeChange(Number(event.target.value))}
            >
              {pageSizeOptions.map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
          </div>
        ) : null}
        <span className="text-sm text-muted-foreground">
          {t("page", { page, total: safeTotal })}
        </span>
      </div>
      <div className="flex gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
        >
          {t("previous")}
        </Button>
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={page >= safeTotal}
          onClick={() => onPageChange(page + 1)}
        >
          {t("next")}
        </Button>
      </div>
    </div>
  );
}
