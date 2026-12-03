"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

// La identidad visual vive en la misma pantalla que la institucional (no hay dos pantallas).
export default function AdminBrandingSettingsPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/admin/settings/institution");
  }, [router]);

  return null;
}
