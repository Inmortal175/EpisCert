"use client";

import { useTranslations } from "next-intl";
import { Search } from "lucide-react";
import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError, apiClient } from "@/lib/api-client";

interface CertificateSummary {
  certificate_type_name: string;
  issued_at: string;
  status: "issued" | "revoked";
  token: string;
}

export function HomeSearch() {
  const t = useTranslations("Home");
  const [dni, setDni] = useState("");
  const [results, setResults] = useState<CertificateSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsLoading(true);
    try {
      const { data } = await apiClient.GET("/public/verify", {
        params: { query: { dni } },
      });
      setResults(data?.certificates ?? []);
    } catch (err) {
      setResults(null);
      if (err instanceof ApiError) {
        if (err.status === 400) {
          setError(t("invalidDni"));
        } else if (err.status === 429) {
          setError(t("tooManyRequests"));
        } else {
          setError(t("error"));
        }
      } else {
        setError(t("error"));
      }
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="w-full max-w-xl space-y-6 text-center">
      <h1 className="text-3xl font-semibold tracking-tight">
        {t("searchTitle")}
      </h1>

      <form
        className="flex items-end justify-center gap-2"
        onSubmit={handleSubmit}
        noValidate
      >
        <div className="space-y-1 text-left">
          <Label htmlFor="dni">{t("searchLabel")}</Label>
          <Input
            id="dni"
            name="dni"
            inputMode="numeric"
            placeholder={t("searchPlaceholder")}
            value={dni}
            onChange={(event) => setDni(event.target.value)}
          />
        </div>
        <Button type="submit" disabled={isLoading}>
          <Search className="h-4 w-4" />
          {t("searchSubmit")}
        </Button>
      </form>

      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}

      {results && results.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t("noResults")}</p>
      ) : null}

      {results && results.length > 0 ? (
        <div className="space-y-2 text-left">
          <h2 className="text-sm font-medium">{t("resultsTitle")}</h2>
          <ul className="space-y-2">
            {results.map((certificate) => (
              <li
                key={certificate.token}
                className="rounded-md border p-3 text-sm"
              >
                <p className="font-medium">
                  {certificate.certificate_type_name}
                </p>
                <p className="text-muted-foreground">
                  {t(`status.${certificate.status}`)}
                </p>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
