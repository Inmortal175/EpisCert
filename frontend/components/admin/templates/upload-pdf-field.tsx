"use client";

import { useTranslations } from "next-intl";
import { Upload } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const MAX_PDF_BYTES = 10 * 1024 * 1024;
const PDF_MAGIC = "%PDF-";

export async function isPdfFile(file: File): Promise<boolean> {
  const head = await readFirstBytes(file, 5);
  let text = "";
  for (const byte of head) {
    text += String.fromCharCode(byte);
  }
  return text === PDF_MAGIC;
}

function readFirstBytes(file: File, count: number): Promise<Uint8Array> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      resolve(new Uint8Array(reader.result as ArrayBuffer));
    };
    reader.onerror = () => {
      reject(reader.error);
    };
    reader.readAsArrayBuffer(file.slice(0, count));
  });
}

function formatSize(bytes: number): string {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export function UploadPdfField({
  file,
  onFileChange,
  error,
}: {
  file: File | null;
  onFileChange: (file: File | null) => void;
  error?: string | null;
}) {
  const t = useTranslations("Templates.upload");
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  async function handleFile(candidate: File) {
    setLocalError(null);
    if (candidate.size > MAX_PDF_BYTES) {
      setLocalError(t("tooLarge"));
      onFileChange(null);
      return;
    }
    if (!(await isPdfFile(candidate))) {
      setLocalError(t("invalidType"));
      onFileChange(null);
      return;
    }
    onFileChange(candidate);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    const candidate = event.dataTransfer.files[0];
    if (candidate) {
      void handleFile(candidate);
    }
  }

  const displayError = localError ?? error ?? null;

  return (
    <div className="space-y-2">
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === " ") {
            inputRef.current?.click();
          }
        }}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={cn(
          "flex cursor-pointer flex-col items-center gap-2 rounded-lg border border-dashed p-6 text-center transition-colors",
          dragging && "border-primary bg-accent/40",
        )}
      >
        <Upload className="h-5 w-5 text-muted-foreground" />
        <span className="text-sm text-muted-foreground">{t("dropHint")}</span>
        <Button type="button" variant="outline" size="sm">
          {t("choose")}
        </Button>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept="application/pdf"
        className="hidden"
        aria-label={t("label")}
        onChange={(event) => {
          const candidate = event.target.files?.[0];
          if (candidate) {
            void handleFile(candidate);
          }
        }}
      />

      {file ? (
        <p className="text-sm text-muted-foreground">
          {t("selected")}: {file.name} ({formatSize(file.size)})
        </p>
      ) : null}

      <p role="note" className="text-xs text-muted-foreground">
        {t("signedPdfLimitation")}
      </p>

      {displayError ? (
        <p role="alert" className="text-sm text-destructive">
          {displayError}
        </p>
      ) : null}
    </div>
  );
}
