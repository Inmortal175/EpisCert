"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import { ErrorState } from "@/components/data/error-state";
import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api-client";
import {
  sendEnrollmentEmails,
  type EmailBatchResult,
} from "@/lib/api/resources";

export function SendEmailsButton({
  enrollmentId,
  issuedCount,
}: {
  enrollmentId: string;
  issuedCount?: number;
}) {
  const t = useTranslations("Emails");
  const [result, setResult] = useState<EmailBatchResult | null>(null);
  const [isPending, setIsPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSend() {
    setIsPending(true);
    setError(null);
    try {
      setResult(await sendEnrollmentEmails(enrollmentId, false));
    } catch (err) {
      // 429: el lote se envió en parte; el cuerpo RFC 7807 trae el resultado parcial.
      const partial = rateLimitedBody(err);
      if (partial) {
        setResult(partial);
      } else {
        setResult(null);
        setError(err instanceof Error ? err.message : t("sendFailed"));
      }
    } finally {
      setIsPending(false);
    }
  }

  const disabled = issuedCount === 0;

  return (
    <div className="space-y-2">
      <ConfirmDialog
        trigger={<Button disabled={disabled}>{t("sendButton")}</Button>}
        title={t("confirmSendTitle")}
        description={t("confirmSendDescription")}
        confirmLabel={t("confirmSend")}
        isPending={isPending}
        onConfirm={handleSend}
      />

      {error ? <ErrorState message={error} /> : null}

      {result ? (
        <div data-testid="email-result" className="space-y-1 text-sm text-muted-foreground">
          <p>
            {t("result", {
              sent: result.sent,
              skipped: result.skipped,
              errors: result.errors,
            })}
          </p>
          {result.deferred > 0 ? (
            <p>{t("resultDeferred", { deferred: result.deferred })}</p>
          ) : null}
          {result.deferred > 0 && (result.retry_after ?? 0) > 0 ? (
            <p>{t("retryIn", { seconds: result.retry_after ?? 0 })}</p>
          ) : null}
          {(result.error_details ?? []).length > 0 ? (
            <ul className="list-disc pl-5">
              {(result.error_details ?? []).map((detail) => (
                <li key={detail.certificate_id}>
                  {detail.email ?? ""}: {t(`errorCodes.${detail.code}`, { defaultValue: detail.message ?? "" })}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

/**
 * `ApiError` (frontend/lib/api-client.ts) guarda el cuerpo RFC 7807 en `problem`;
 * no tiene `body`. El 429 del backend trae el resultado parcial en ese cuerpo.
 */
export function rateLimitedBody(err: unknown): EmailBatchResult | null {
  // Comprobación por forma (ApiError también se identifica por status y problem).
  const apiErr = err as Partial<ApiError> | null;
  if (apiErr && apiErr.status === 429 && apiErr.problem) {
    return apiErr.problem as unknown as EmailBatchResult;
  }
  return null;
}
