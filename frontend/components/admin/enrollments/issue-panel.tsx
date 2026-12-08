"use client";

import { useEffect, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { CheckCircle2, Loader2, Send } from "lucide-react";

import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useApiMutation } from "@/lib/api/hooks";
import {
  issueEnrollment,
  markEnrollmentReady,
  type BatchResult,
  type EnrollmentStatus,
  type IssueAccepted,
} from "@/lib/api/resources";

/** Cada cuánto se consulta el avance de una emisión en segundo plano. */
const POLL_MS = 3000;
/** Sin avance durante este tiempo se ofrece reanudar (RN-09.15, RN-09.17). */
const STALE_MS = 120_000;

interface IssuePanelProps {
  enrollmentId: string;
  status: EnrollmentStatus;
  counts?: {
    total?: number;
    issued?: number;
    error?: number;
  };
  onChanged?: () => void;
}

function isAsync(
  response: BatchResult | IssueAccepted,
): response is IssueAccepted {
  return "mode" in response && response.mode === "async";
}

export function IssuePanel({
  enrollmentId,
  status,
  counts,
  onChanged,
}: IssuePanelProps) {
  const t = useTranslations("Enrollments.issue");
  const markReady = useApiMutation(markEnrollmentReady);
  const issue = useApiMutation(issueEnrollment);
  const [result, setResult] = useState<BatchResult | null>(null);

  const issuing = status === "issuing";
  const done = (counts?.issued ?? 0) + (counts?.error ?? 0);
  const total = counts?.total ?? 0;

  // Sondeo del avance mientras el lote se emite en segundo plano.
  const onChangedRef = useRef(onChanged);
  onChangedRef.current = onChanged;
  useEffect(() => {
    if (!issuing) return;
    const timer = setInterval(() => onChangedRef.current?.(), POLL_MS);
    return () => clearInterval(timer);
  }, [issuing]);

  // Sin avance en STALE_MS: probablemente el worker está detenido.
  const [stalled, setStalled] = useState(false);
  useEffect(() => {
    setStalled(false);
    if (!issuing) return;
    const timer = setTimeout(() => setStalled(true), STALE_MS);
    return () => clearTimeout(timer);
  }, [issuing, done]);

  const [wasIssuing, setWasIssuing] = useState(false);
  useEffect(() => {
    if (issuing) setWasIssuing(true);
  }, [issuing]);

  const handleMarkReady = async () => {
    try {
      await markReady.mutate(enrollmentId);
      onChanged?.();
    } catch {
      /* error surfaced below */
    }
  };

  const handleIssue = async () => {
    try {
      const response = await issue.mutate(enrollmentId);
      // 202: el avance se lee de la promoción; no hay resultado todavía.
      setResult(isAsync(response) ? null : response);
      // Un lote pequeño puede terminar antes del primer sondeo.
      if (isAsync(response)) setWasIssuing(true);
      onChanged?.();
    } catch {
      setResult(null);
    }
  };

  const error = markReady.error ?? issue.error;

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>{t("title")}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">{t("description")}</p>

          {status === "ready" ? (
            <Alert>
              <CheckCircle2 className="h-4 w-4" />
              <AlertDescription>{t("ready")}</AlertDescription>
            </Alert>
          ) : null}
          {status === "issued" && wasIssuing ? (
            <Alert>
              <CheckCircle2 className="h-4 w-4" />
              <AlertDescription>{t("success")}</AlertDescription>
            </Alert>
          ) : null}
          {issuing ? (
            <div className="space-y-2" aria-live="polite">
              <div className="flex items-center gap-2 text-sm font-medium">
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                {t("inProgress")}
                <span className="tabular-nums text-muted-foreground">
                  {t("progress", { done, total })}
                </span>
              </div>
              <div
                role="progressbar"
                aria-label={t("progressLabel")}
                aria-valuemin={0}
                aria-valuemax={total}
                aria-valuenow={done}
                className="h-2 w-full overflow-hidden rounded bg-muted"
              >
                <div
                  className="h-full bg-primary transition-all"
                  style={{ width: `${total > 0 ? (done / total) * 100 : 0}%` }}
                />
              </div>
              <p className="text-xs text-muted-foreground">
                {t("inProgressHint")}
              </p>
            </div>
          ) : null}
          {issuing && stalled ? (
            <Alert variant="destructive">
              <AlertDescription className="space-y-2">
                <span className="block font-medium">{t("stalled")}</span>
                <span className="block">{t("stalledHint")}</span>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={issue.isLoading}
                  onClick={handleIssue}
                >
                  {t("resume")}
                </Button>
              </AlertDescription>
            </Alert>
          ) : null}
          {error ? (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          ) : null}

          <div className="flex flex-wrap gap-2">
            <ConfirmDialog
              trigger={
                <Button
                  variant="outline"
                  disabled={
                    !["draft", "issued"].includes(status) ||
                    markReady.isLoading
                  }
                >
                  {t("markReady")}
                </Button>
              }
              title={t("confirmMarkReadyTitle")}
              description={t("confirmMarkReadyDescription")}
              confirmLabel={t("markReady")}
              isPending={markReady.isLoading}
              onConfirm={handleMarkReady}
            />
            <ConfirmDialog
              trigger={
                <Button
                  disabled={status !== "ready" || issue.isLoading}
                >
                  <Send className="mr-2 h-4 w-4" />
                  {t("issue")}
                </Button>
              }
              title={t("confirmIssueTitle")}
              description={t("confirmIssueDescription")}
              confirmLabel={t("issue")}
              isPending={issue.isLoading}
              onConfirm={handleIssue}
            />
          </div>
        </CardContent>
      </Card>

      {result ? (
        <Card>
          <CardHeader>
            <CardTitle>{t("resultTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <dl className="grid grid-cols-3 gap-4">
              <div>
                <dt className="text-xs text-muted-foreground">{t("issued")}</dt>
                <dd className="text-2xl tabular-nums">{result.issued}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">{t("errors")}</dt>
                <dd className="text-2xl tabular-nums">{result.errors}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">{t("skipped")}</dt>
                <dd className="text-2xl tabular-nums">{result.skipped}</dd>
              </div>
            </dl>
            {result.error_details && result.error_details.length > 0 ? (
              <ul className="space-y-1 text-sm">
                {result.error_details.map((detail, index) => (
                  <li key={index} className="text-destructive">
                    {detail.error_code}: {detail.error_message}
                  </li>
                ))}
              </ul>
            ) : null}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
