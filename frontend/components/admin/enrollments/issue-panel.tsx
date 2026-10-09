"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { CheckCircle2, Send } from "lucide-react";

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
} from "@/lib/api/resources";

interface IssuePanelProps {
  enrollmentId: string;
  status: EnrollmentStatus;
  onChanged?: () => void;
}

export function IssuePanel({
  enrollmentId,
  status,
  onChanged,
}: IssuePanelProps) {
  const t = useTranslations("Enrollments.issue");
  const markReady = useApiMutation(markEnrollmentReady);
  const issue = useApiMutation(issueEnrollment);
  const [result, setResult] = useState<BatchResult | null>(null);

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
      const batch = await issue.mutate(enrollmentId);
      setResult(batch);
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
                  disabled={
                    !(status === "ready" || status === "issuing") ||
                    issue.isLoading
                  }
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
