"use client";

import { PageHeader } from "@/components/admin/page-header";
import { SignersManager } from "@/components/admin/signing/signers-manager";

export default function SigningPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Firma de órdenes"
        description="Quiénes pueden autorizar la emisión con su DNIe y si la orden firmada es obligatoria."
        breadcrumbs={[
          { label: "Administración", href: "/admin" },
          { label: "Firma de órdenes" },
        ]}
      />
      <SignersManager />
    </div>
  );
}
