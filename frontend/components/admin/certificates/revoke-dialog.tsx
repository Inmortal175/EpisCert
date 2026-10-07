"use client";

import { useTranslations } from "next-intl";
import { useState, type FormEvent } from "react";

import { ErrorState } from "@/components/data/error-state";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApiMutation } from "@/lib/api/hooks";
import { revokeCertificate } from "@/lib/api/resources";
import { mapZodIssues, revokeCertificateSchema } from "@/lib/validation";

export function RevokeDialog({
  certificateId,
  onRevoked,
}: {
  certificateId: string;
  onRevoked: () => void;
}) {
  const t = useTranslations("Certificates");
  const tCommon = useTranslations("Common");
  const tValidation = useTranslations("Validation");

  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [fieldError, setFieldError] = useState<string | undefined>();
  const revoke = useApiMutation(revokeCertificate);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsed = revokeCertificateSchema.safeParse({ reason });
    if (!parsed.success) {
      setFieldError(
        mapZodIssues<"reason">(parsed.error, tValidation).reason,
      );
      return;
    }
    setFieldError(undefined);
    try {
      await revoke.mutate(certificateId, parsed.data.reason);
      setOpen(false);
      onRevoked();
    } catch {
      // el error se muestra vía revoke.error
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="destructive">{t("revoke")}</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("revokeTitle")}</DialogTitle>
          <DialogDescription>{t("revokeDescription")}</DialogDescription>
        </DialogHeader>
        <form className="mt-4 space-y-3" onSubmit={handleSubmit} noValidate>
          <div className="space-y-1">
            <Label htmlFor="reason">{t("revokeReason")}</Label>
            <Input
              id="reason"
              value={reason}
              onChange={(event) => setReason(event.target.value)}
            />
            {fieldError ? (
              <p role="alert" className="text-sm text-destructive">
                {fieldError}
              </p>
            ) : null}
          </div>

          {revoke.error ? <ErrorState message={revoke.error} /> : null}

          <DialogFooter>
            <DialogClose asChild>
              <Button type="button" variant="outline">
                {tCommon("cancel")}
              </Button>
            </DialogClose>
            <Button
              type="submit"
              variant="destructive"
              disabled={revoke.isLoading}
            >
              {revoke.isLoading ? tCommon("loading") : t("revoke")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
