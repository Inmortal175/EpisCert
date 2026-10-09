"use client";

import { useTranslations } from "next-intl";

import { ApiError } from "@/lib/api-client";

export type ErrorsTranslator = (
  key:
    | "unauthorized"
    | "forbidden"
    | "notFound"
    | "conflict"
    | "tooManyRequests"
    | "network"
    | "unknown",
) => string;

export type ApiErrorMessage = (error: unknown) => string;

/**
 * Traduce un error de API a un mensaje para el usuario.
 *
 * Prefiere el `detail` del problema RFC 7807 (mensaje de dominio en español,
 * p. ej. "No existe una versión de plantilla publicada.") y solo cae al
 * mensaje genérico por estado cuando no hay `detail`.
 */
export function messageForError(error: unknown, t: ErrorsTranslator): string {
  if (error instanceof ApiError) {
    const detail = error.problem?.detail;
    if (typeof detail === "string" && detail.trim() !== "") {
      return detail;
    }
    if (error.status === 401) return t("unauthorized");
    if (error.status === 403) return t("forbidden");
    if (error.status === 404) return t("notFound");
    if (error.status === 409) return t("conflict");
    if (error.status === 429) return t("tooManyRequests");
    return t("unknown");
  }
  return t("network");
}

export function useApiErrorMessage(): ApiErrorMessage {
  const t = useTranslations("Errors");

  return (error: unknown): string => messageForError(error, t);
}
