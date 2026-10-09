"use client";

import { useCallback, useState } from "react";
import { useTranslations } from "next-intl";

import { messageForError } from "@/lib/api/hooks/use-api-error";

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
        setError(messageForError(err, t));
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
