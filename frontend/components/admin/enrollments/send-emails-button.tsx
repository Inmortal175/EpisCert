"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import { ErrorState } from "@/components/data/error-state";
import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Button } from "@/components/ui/button";
import { useApiMutation } from "@/lib/api/hooks";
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
  const send = useApiMutation(sendEnrollmentEmails);

  async function handleSend() {
    try {
      const response = await send.mutate(enrollmentId, false);
      setResult(response);
    } catch {
      // el error se muestra vía send.error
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
        isPending={send.isLoading}
        onConfirm={handleSend}
      />

      {send.error ? <ErrorState message={send.error} /> : null}

      {result ? (
        <p
          data-testid="email-result"
          className="text-sm text-muted-foreground"
        >
          {t("result", {
            sent: result.sent,
            skipped: result.skipped,
            errors: result.errors,
          })}
        </p>
      ) : null}
    </div>
  );
}
