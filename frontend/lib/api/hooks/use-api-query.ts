"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslations } from "next-intl";

import { ApiError } from "@/lib/api-client";

export interface ApiQueryResult<T> {
  data: T | null;
  error: string | null;
  isLoading: boolean;
  refetch: () => void;
}

export function useApiQuery<T>(
  key: string,
  fetcher: () => Promise<T>,
): ApiQueryResult<T> {
  const t = useTranslations("Errors");
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [reloadToken, setReloadToken] = useState(0);

  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  useEffect(() => {
    let active = true;
    setIsLoading(true);
    setError(null);

    fetcherRef
      .current()
      .then((result) => {
        if (active) {
          setData(result);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(toMessage(err, t));
        }
      })
      .finally(() => {
        if (active) {
          setIsLoading(false);
        }
      });

    return () => {
      active = false;
    };
    // `key` codifica todos los parámetros; `t` es estable por locale.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, reloadToken]);

  const refetch = useCallback(() => setReloadToken((value) => value + 1), []);

  return { data, error, isLoading, refetch };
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
