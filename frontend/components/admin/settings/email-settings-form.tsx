"use client";

import { useTranslations } from "next-intl";
import { Eye, EyeOff } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { z } from "zod";

import { ErrorState } from "@/components/data/error-state";
import { FormField } from "@/components/forms/form-field";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useApiMutation, useApiQuery } from "@/lib/api/hooks";
import {
  getEmailSettings,
  testEmailSettings,
  updateEmailSettings,
} from "@/lib/api/resources";

const emailSettingsSchema = z.object({
  host: z.string().trim().min(1),
  port: z.coerce.number().int().min(1).max(65535),
  username: z.string().trim().optional(),
  password: z.string().optional(),
  from_name: z.string().trim().optional(),
  from_email: z.union([z.literal(""), z.string().trim().email()]).optional(),
  use_tls: z.boolean(),
});

type EmailSettingsValues = z.infer<typeof emailSettingsSchema>;

const EMPTY: EmailSettingsValues = {
  host: "",
  port: 587,
  username: "",
  password: "",
  from_name: "",
  from_email: "",
  use_tls: true,
};

export function EmailSettingsForm() {
  const t = useTranslations("Emails");
  const query = useApiQuery("email-settings", getEmailSettings);
  const update = useApiMutation(updateEmailSettings);
  const connectionTest = useApiMutation(testEmailSettings);

  const [values, setValues] = useState<EmailSettingsValues>(EMPTY);
  const [saved, setSaved] = useState(false);
  const [tested, setTested] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [fieldError, setFieldError] = useState<string | null>(null);
  const initialized = useRef(false);
  const touched = useRef(false);

  useEffect(() => {
    if (!query.data || initialized.current || touched.current) {
      return;
    }
    initialized.current = true;
    setValues({
      host: query.data.host ?? "",
      port: query.data.port ?? 587,
      username: query.data.username ?? "",
      password: "",
      from_name: query.data.from_name ?? "",
      from_email: query.data.from_email ?? "",
      use_tls: query.data.use_tls ?? true,
    });
  }, [query.data]);

  function update2<K extends keyof EmailSettingsValues>(
    field: K,
    value: EmailSettingsValues[K],
  ) {
    touched.current = true;
    setValues((previous) => ({ ...previous, [field]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved(false);
    const parsed = emailSettingsSchema.safeParse(values);
    if (!parsed.success) {
      setFieldError(t("settingsTitle"));
      return;
    }
    setFieldError(null);
    const body = { ...parsed.data };
    if (!body.password) {
      delete body.password;
    }
    try {
      await update.mutate(body);
      // El campo queda vacío tras guardar: la contraseña ya está en el servidor (cifrada).
      setValues((previous) => ({ ...previous, password: "" }));
      setSaved(true);
      void query.refetch?.();
    } catch {
      // el error se muestra vía update.error
    }
  }

  async function handleTest() {
    setTested(false);
    try {
      await connectionTest.mutate(values.from_email ?? "");
      setTested(true);
    } catch {
      // el motivo se muestra vía connectionTest.error
    }
  }

  return (
    <form className="max-w-xl space-y-4" onSubmit={handleSubmit} noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField id="host" label={t("host")} error={fieldError ?? undefined}>
          <Input
            id="host"
            value={values.host}
            onChange={(event) => update2("host", event.target.value)}
          />
        </FormField>
        <FormField id="port" label={t("port")}>
          <Input
            id="port"
            type="number"
            value={values.port}
            onChange={(event) => update2("port", Number(event.target.value))}
          />
        </FormField>
        <FormField id="username" label={t("username")}>
          <Input
            id="username"
            value={values.username ?? ""}
            onChange={(event) => update2("username", event.target.value)}
          />
        </FormField>
        <FormField id="password" label={t("password")}>
          <div className="relative">
            <Input
              id="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              placeholder={query.data?.password_set ? "••••••••" : ""}
              className="pr-10"
              value={values.password ?? ""}
              onChange={(event) => update2("password", event.target.value)}
            />
            <button
              type="button"
              onClick={() => setShowPassword((current) => !current)}
              aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}
              aria-pressed={showPassword}
              className="absolute inset-y-0 right-0 flex w-10 items-center justify-center text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring rounded-r-md"
            >
              {showPassword ? <EyeOff className="h-4 w-4" aria-hidden="true" /> : <Eye className="h-4 w-4" aria-hidden="true" />}
            </button>
          </div>
          <p className="text-xs text-muted-foreground" data-testid="password-status">
            {query.data?.password_set
              ? "Hay una contraseña guardada. Déjela vacía para conservarla."
              : "No hay contraseña guardada todavía."}
          </p>
        </FormField>
        <FormField id="from-name" label={t("fromName")}>
          <Input
            id="from-name"
            value={values.from_name ?? ""}
            onChange={(event) => update2("from_name", event.target.value)}
          />
        </FormField>
        <FormField id="from-email" label={t("fromEmail")}>
          <Input
            id="from-email"
            value={values.from_email ?? ""}
            onChange={(event) => update2("from_email", event.target.value)}
          />
        </FormField>
      </div>

      <div className="flex items-center gap-2">
        <input
          id="use-tls"
          type="checkbox"
          className="h-4 w-4 rounded border-input"
          checked={values.use_tls}
          onChange={(event) => update2("use_tls", event.target.checked)}
        />
        <Label htmlFor="use-tls">{t("useTls")}</Label>
      </div>

      {update.error ? <ErrorState message={update.error} /> : null}
      {connectionTest.error ? <ErrorState message={connectionTest.error} /> : null}
      {saved ? <p className="text-sm text-emerald-600">{t("saved")}</p> : null}
      {tested ? <p className="text-sm text-emerald-600">{t("testSent")}</p> : null}

      <div className="flex gap-2">
        <Button type="submit" disabled={update.isLoading}>
          {t("save")}
        </Button>
        <Button
          type="button"
          variant="outline"
          onClick={handleTest}
          disabled={connectionTest.isLoading}
        >
          {connectionTest.isLoading ? t("testing") : t("test")}
        </Button>
      </div>
    </form>
  );
}
