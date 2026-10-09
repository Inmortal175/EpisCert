"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { UserPlus } from "lucide-react";

import { ParticipantForm } from "@/components/admin/enrollments/participant-form";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

interface AddParticipantDialogProps {
  enrollmentId: string;
  certificateTypeId: string;
  onAdded?: () => void;
}

/** Modal para dar de alta un asistente (PersonEnrollment) en la promoción. */
export function AddParticipantDialog({
  enrollmentId,
  certificateTypeId,
  onAdded,
}: AddParticipantDialogProps) {
  const t = useTranslations("Enrollments");
  const [open, setOpen] = useState(false);

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm">
          <UserPlus className="mr-2 h-4 w-4" />
          {t("actions.addParticipant")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("participant.title")}</DialogTitle>
          <DialogDescription>{t("participant.description")}</DialogDescription>
        </DialogHeader>
        <div className="mt-4">
          <ParticipantForm
            enrollmentId={enrollmentId}
            certificateTypeId={certificateTypeId}
            showCard={false}
            onAdded={() => {
              onAdded?.();
              setOpen(false);
            }}
          />
        </div>
      </DialogContent>
    </Dialog>
  );
}
