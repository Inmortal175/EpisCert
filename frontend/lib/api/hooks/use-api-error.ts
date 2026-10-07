"use client";

import { useTranslations } from "next-intl";

import { ApiError } from "@/lib/api-client";

export type ApiErrorMessage = (error: unknown) => string;

export function useApiErrorMessage(): ApiErrorMessage {
  const t = useTranslations("Errors");

  return (error: unknown): string => {
    if (error instanceof ApiError) {
      if (error.status === 401) return t("unauthorized");
      if (error.status === 403) return t("forbidden");
      if (error.status === 404) return t("notFound");
      if (error.status === 409) return t("conflict");
      if (error.status === 429) return t("tooManyRequests");
      return error.problem?.detail ?? t("unknown");
    }
    return t("network");
  };
}
