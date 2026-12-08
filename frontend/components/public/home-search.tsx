"use client";

import { useTranslations } from "next-intl";
import { Download, FileSearch, Search, ShieldAlert, ShieldCheck } from "lucide-react";
import { useState, useEffect, type FormEvent } from "react";

import { CertificateActions } from "@/components/public/certificate-actions";
import { getPublicThemeSettings } from "@/lib/api/resources/theme";
import { Pagination } from "@/components/data/pagination";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ApiError, apiClient } from "@/lib/api-client";
import { withBasePath } from "@/lib/config";
import { downloadCsv, toCsv } from "@/lib/csv";
import { formatDateTime } from "@/lib/format";
import {
  filterCertificates,
  uniqueTypes,
  type CertificateSummary,
  type StatusFilter,
} from "@/lib/public/certificates";

const DEFAULT_PAGE_SIZE = 5;

function StatusBadge({ status, label }: { status: "issued" | "revoked"; label: string }) {
  const isRevoked = status === "revoked";
  return (
    <Badge variant={isRevoked ? "destructive" : "success"} className="gap-1">
      {isRevoked ? (
        <ShieldAlert className="h-3 w-3" />
      ) : (
        <ShieldCheck className="h-3 w-3" />
      )}
      {label}
    </Badge>
  );
}

interface HomeSearchProps {
  themeSettings?: { logo_url?: string | null } | null;
}

export function HomeSearch({ themeSettings: initialThemeSettings }: HomeSearchProps = {}) {
  const t = useTranslations("Home");
  const [dni, setDni] = useState("");
  const [results, setResults] = useState<CertificateSummary[] | null>(null);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [typeFilter, setTypeFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(DEFAULT_PAGE_SIZE);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [logoUrl, setLogoUrl] = useState<string | null>(null);

  // Cargar tema si no se proporcionó
  useEffect(() => {
    if (initialThemeSettings?.logo_url) {
      setLogoUrl(initialThemeSettings.logo_url);
      return;
    }

    let mounted = true;
    const loadTheme = async () => {
      try {
        const settings = await getPublicThemeSettings();
        if (mounted && settings?.logo_url) {
          setLogoUrl(settings.logo_url);
        }
      } catch {
        // Silently fail, use default logo
      }
    };
    loadTheme();
    return () => {
      mounted = false;
    };
  }, [initialThemeSettings?.logo_url]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsLoading(true);
    try {
      const { data } = await apiClient.GET("/public/verify", {
        params: { query: { dni } },
      });
      setResults(data?.certificates ?? []);
      setStatusFilter("all");
      setTypeFilter("all");
      setPage(1);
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

  const filtered = results
    ? filterCertificates(results, { status: statusFilter, type: typeFilter })
    : [];
  const typeOptions = results ? uniqueTypes(results) : [];
  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const currentPage = Math.min(page, totalPages);
  const pageItems = filtered.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize,
  );

  function handleExport() {
    if (filtered.length === 0) {
      return;
    }
    const headers = [
      t("columns.certificate"),
      t("columns.code"),
      t("columns.issuedAt"),
      t("columns.status"),
    ];
    const rows = filtered.map((certificate) => [
      certificate.certificate_type_name,
      certificate.certificate_code,
      formatDateTime(certificate.issued_at),
      t(`status.${certificate.status}`),
    ]);
    downloadCsv(`certificados-${dni}.csv`, toCsv(headers, rows));
  }

  return (
    <div className="w-full">
      <section className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-blue-900 text-white">
        <div className="mx-auto flex max-w-5xl flex-col items-center gap-4 px-6 py-16 text-center">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={
              logoUrl ??
              process.env.NEXT_PUBLIC_LOGO_URL ??
              withBasePath("/logo.svg")
            }
            alt={t("appName")}
            className="h-14 w-auto brightness-0 invert"
          />
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
            {t("heroTitle")}
          </h1>
          <p className="max-w-2xl text-sm text-white/75 sm:text-base">
            {t("heroSubtitle")}
          </p>
        </div>
      </section>

      <div className="relative z-10 mx-auto -mt-8 w-full max-w-3xl px-4 sm:px-6">
        <Card className="shadow-lg">
          <CardContent className="p-6">
            <form
              className="flex flex-col gap-3 sm:flex-row sm:items-end"
              onSubmit={handleSubmit}
              noValidate
            >
              <div className="flex-1 space-y-1">
                <Label htmlFor="dni">{t("searchLabel")}</Label>
                <Input
                  id="dni"
                  name="dni"
                  inputMode="numeric"
                  maxLength={8}
                  placeholder={t("searchPlaceholder")}
                  value={dni}
                  onChange={(event) => setDni(event.target.value)}
                  aria-describedby="dni-hint"
                />
                <p id="dni-hint" className="text-xs text-muted-foreground">
                  {t("searchHint")}
                </p>
              </div>
              <Button type="submit" disabled={isLoading} className="sm:mb-5">
                <Search className="h-4 w-4" />
                {isLoading ? t("searching") : t("searchSubmit")}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      <section
        className="mx-auto w-full max-w-5xl space-y-4 px-4 py-10 sm:px-6"
        aria-live="polite"
      >
        {error ? (
          <div
            role="alert"
            className="rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive"
          >
            {error}
          </div>
        ) : null}

        {results === null && !error ? (
          <div className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
            <FileSearch className="mx-auto mb-2 h-8 w-8 opacity-60" />
            {t("initialHint")}
          </div>
        ) : null}

        {results !== null && results.length === 0 ? (
          <div className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
            <ShieldAlert className="mx-auto mb-2 h-8 w-8 opacity-60" />
            {t("noResults")}
          </div>
        ) : null}

        {results !== null && results.length > 0 ? (
          <>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-semibold">{t("resultsTitle")}</h2>
              <Badge variant="secondary">
                {filtered.length}
                {filtered.length !== results.length ? ` / ${results.length}` : ""}
              </Badge>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-end">
              <div className="space-y-1">
                <Label
                  htmlFor="filter-status"
                  className="text-xs text-muted-foreground"
                >
                  {t("filters.status")}
                </Label>
                <select
                  id="filter-status"
                  className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm sm:w-auto"
                  value={statusFilter}
                  onChange={(event) => {
                    setStatusFilter(event.target.value as StatusFilter);
                    setPage(1);
                  }}
                >
                  <option value="all">{t("filters.all")}</option>
                  <option value="issued">{t("status.issued")}</option>
                  <option value="revoked">{t("status.revoked")}</option>
                </select>
              </div>

              <div className="space-y-1">
                <Label
                  htmlFor="filter-type"
                  className="text-xs text-muted-foreground"
                >
                  {t("filters.type")}
                </Label>
                <select
                  id="filter-type"
                  className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm sm:w-auto"
                  value={typeFilter}
                  onChange={(event) => {
                    setTypeFilter(event.target.value);
                    setPage(1);
                  }}
                >
                  <option value="all">{t("filters.all")}</option>
                  {typeOptions.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </div>

              <Button
                type="button"
                variant="outline"
                size="sm"
                className="sm:ml-auto"
                disabled={filtered.length === 0}
                onClick={handleExport}
              >
                <Download className="h-4 w-4" />
                {t("exportCsv")}
              </Button>
            </div>

            {filtered.length === 0 ? (
              <div className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
                {t("noMatches")}
              </div>
            ) : null}

            {filtered.length > 0 ? (
              <>
                <div className="hidden md:block">
                  <Card>
                    <CardContent className="p-0">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>{t("columns.certificate")}</TableHead>
                            <TableHead>{t("columns.code")}</TableHead>
                            <TableHead>{t("columns.issuedAt")}</TableHead>
                            <TableHead>{t("columns.status")}</TableHead>
                            <TableHead className="text-right">
                              {t("columns.actions")}
                            </TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {pageItems.map((certificate) => (
                            <TableRow key={certificate.token}>
                              <TableCell className="font-medium">
                                {certificate.certificate_type_name}
                              </TableCell>
                              <TableCell className="font-mono text-xs text-muted-foreground">
                                {certificate.certificate_code || "—"}
                              </TableCell>
                              <TableCell className="text-sm">
                                {formatDateTime(certificate.issued_at)}
                              </TableCell>
                              <TableCell>
                                <StatusBadge
                                  status={certificate.status}
                                  label={t(`status.${certificate.status}`)}
                                />
                              </TableCell>
                              <TableCell className="text-right">
                                <div className="flex justify-end">
                                  <CertificateActions
                                    token={certificate.token}
                                    viewLabel={t("view")}
                                    downloadLabel={t("download")}
                                  />
                                </div>
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </CardContent>
                  </Card>
                </div>

                <div className="space-y-3 md:hidden">
                  {pageItems.map((certificate) => (
                    <Card key={certificate.token}>
                      <CardContent className="space-y-3 p-4">
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate font-medium">
                              {certificate.certificate_type_name}
                            </p>
                            <p className="truncate font-mono text-xs text-muted-foreground">
                              {certificate.certificate_code || "—"}
                            </p>
                          </div>
                          <StatusBadge
                            status={certificate.status}
                            label={t(`status.${certificate.status}`)}
                          />
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {t("columns.issuedAt")}:{" "}
                          {formatDateTime(certificate.issued_at)}
                        </p>
                        <CertificateActions
                          token={certificate.token}
                          viewLabel={t("view")}
                          downloadLabel={t("download")}
                        />
                      </CardContent>
                    </Card>
                  ))}
                </div>

                <Pagination
                  page={currentPage}
                  totalPages={totalPages}
                  pageSize={pageSize}
                  onPageSizeChange={(size) => {
                    setPageSize(size);
                    setPage(1);
                  }}
                  onPageChange={setPage}
                />
              </>
            ) : null}
          </>
        ) : null}
      </section>
    </div>
  );
}
