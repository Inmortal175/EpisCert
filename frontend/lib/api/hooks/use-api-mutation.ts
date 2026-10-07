"use client";

import { useCallback, useState } from "react";
import { useTranslations } from "next-intl";

import { ApiError } from "@/lib/api-client";

export interface ApiMutationResult<TArgs extends unknown[], TResult> {
  mutate: (...args: TArgs) => Promise<TResult>;
  isLoading: boolean;
  error: string | null;
  reset: () => void;
}

export function useApiMutation<TArgs extends unknown[], TResult>(
  mutator: (...args: TArgs) => Promise<TResult>,
): ApiMutationResult<TArgs, TResult> {
  const t = useTranslations("Errors");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const mutate = useCallback(
    async (...args: TArgs): Promise<TResult> => {
      setIsLoading(true);
      setError(null);
      try {
        return await mutator(...args);
      } catch (err: unknown) {
        setError(toMessage(err, t));
        throw err;
      } finally {
        setIsLoading(false);
      }
    },
    [mutator, t],
  );

  const reset = useCallback(() => setError(null), []);

  return { mutate, isLoading, error, reset };
}

type ErrorsTranslator = (key: "unauthorized" | "forbidden" | "notFound" | "conflict" | "tooManyRequests" | "network" | "unknown") => string;

function toMessage(error: unknown, t: ErrorsTranslator): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return t("unauthorized");
    if (error.status === 403) return t("forbidden");
    if (error.status === 404) return t("notFound");
    if (error.status === 409) return t("conflict");
    if (error.status === 429) return t("tooManyRequests");
    return error.problem?.detail ?? t("unknown");
  }
  return t("network");
}
