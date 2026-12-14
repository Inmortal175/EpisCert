"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { ShieldCheck, ShieldX } from "lucide-react";

import { CertificateActions } from "@/components/public/certificate-actions";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { LoadingState } from "@/components/data/loading-state";
import { ApiError, apiClient } from "@/lib/api-client";
import { apiBaseUrl } from "@/lib/config";
import { formatDateTime } from "@/lib/format";

interface TokenVerificationProps {
  token: string;
}

type Result = {
  certificate_type_name: string;
  issued_at: string;
  status: "issued" | "revoked";
  revoked_at?: string | null;
  revocation_reason?: string | null;
  order?: {
    code: string;
    required_signatures: number;
    signed: number;
    proof_valid: boolean;
    signed_pdf_available: boolean;
    signers: { name: string; role: string; signed_at?: string | null }[];
  } | null;
};

export function TokenVerification({ token }: TokenVerificationProps) {
  const t = useTranslations("VerifyToken");
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const { data } = await apiClient.GET("/public/verify/{token}", {
          params: { path: { token } },
        });
        if (active) setResult((data as Result) ?? null);
      } catch (err) {
        if (!active) return;
        if (err instanceof ApiError && err.status === 404) {
          setError(t("notFound"));
        } else if (err instanceof ApiError && err.status === 410) {
          setError(t("expired"));
        } else if (err instanceof ApiError && err.status === 429) {
          setError(t("tooManyRequests"));
        } else {
          setError(t("error"));
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  return (
    <Card className="w-full max-w-xl">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          {result?.status === "revoked" ? (
            <ShieldX className="h-5 w-5 text-destructive" />
          ) : (
            <ShieldCheck className="h-5 w-5 text-success" />
          )}
          {t("title")}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {isLoading ? (
          <LoadingState rows={2} />
        ) : error ? (
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        ) : result ? (
          <div className="space-y-4">
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="text-muted-foreground">{t("type")}</dt>
                <dd className="font-medium">{result.certificate_type_name}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">{t("issuedAt")}</dt>
                <dd>{formatDateTime(result.issued_at)}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">{t("status")}</dt>
                <dd>
                  <Badge
                    variant={
                      result.status === "revoked" ? "destructive" : "success"
                    }
                  >
                    {t(`statuses.${result.status}`)}
                  </Badge>
                </dd>
              </div>
              {result.status === "revoked" ? (
                <>
                  {result.revoked_at ? (
                    <div>
                      <dt className="text-muted-foreground">{t("revokedAt")}</dt>
                      <dd>{formatDateTime(result.revoked_at)}</dd>
                    </div>
                  ) : null}
                  {result.revocation_reason ? (
                    <div>
                      <dt className="text-muted-foreground">
                        {t("revocationReason")}
                      </dt>
                      <dd>{result.revocation_reason}</dd>
                    </div>
                  ) : null}
                </>
              ) : null}
            </dl>

            {result.order ? (
              <section aria-labelledby="order-title" className="space-y-2 rounded-md border p-3 text-sm">
                <h3 id="order-title" className="font-medium">
                  Orden de emisión
                </h3>
                <p>
                  <span className="font-mono">{result.order.code}</span>{" "}
                  <span className="text-muted-foreground">
                    {`${result.order.signed} de ${result.order.required_signatures} firmas`}
                  </span>
                </p>
                <ul className="space-y-1">
                  {result.order.signers.map((signer) => (
                    <li key={`${signer.name}-${signer.role}`}>
                      {signer.name} · {signer.role}
                      {signer.signed_at ? ` · ${formatDateTime(signer.signed_at)}` : ""}
                    </li>
                  ))}
                </ul>
                <p className={result.order.proof_valid ? "text-success" : "text-destructive"}>
                  {result.order.proof_valid
                    ? "Pertenencia al lote verificada"
                    : "No se pudo verificar la pertenencia al lote"}
                </p>
                {result.order.signed_pdf_available ? (
                  <a
                    className="underline"
                    href={`${apiBaseUrl()}/public/certificates/${token}/order`}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Ver orden firmada (PDF)
                  </a>
                ) : null}
              </section>
            ) : null}

            <CertificateActions
              token={token}
              viewLabel={t("viewCertificate")}
              downloadLabel={t("downloadCertificate")}
              size="default"
            />

            {/* Back to home link */}
            <div className="flex justify-center pt-2">
              <Button variant="ghost" asChild>
                <Link href="/">{t("backHome")}</Link>
              </Button>
            </div>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
