"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { PdfViewerDialog } from "@/components/ui/pdf-viewer-dialog";

export function ViewPdfButton({
  load,
  fileName,
  label,
}: {
  load: () => Promise<ArrayBuffer>;
  fileName: string;
  label: string;
}) {
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<ArrayBuffer | null>(null);
  const [hasError, setHasError] = useState(false);

  async function handleClick() {
    setHasError(false);
    try {
      const buffer = await load();
      setData(buffer);
      setOpen(true);
    } catch {
      setHasError(true);
    }
  }

  return (
    <>
      <Button type="button" variant="ghost" size="sm" onClick={handleClick}>
        {label}
      </Button>
      {hasError ? (
        <span role="alert" className="text-xs text-destructive">
          {label}
        </span>
      ) : null}
      {data ? (
        <PdfViewerDialog
          open={open}
          onOpenChange={setOpen}
          src={data}
          fileName={fileName}
        />
      ) : null}
    </>
  );
}
