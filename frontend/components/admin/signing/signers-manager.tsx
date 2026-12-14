"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useTranslations } from "next-intl";

import { ConfirmDialog } from "@/components/forms/confirm-dialog";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { messageForError } from "@/lib/api/hooks/use-api-error";
import {
  createSigner,
  deactivateSigner,
  listSigners,
  retrieveSigningSettings,
  updateSigningSettings,
  type Signer,
} from "@/lib/api/resources";

/** Firmantes autorizados y modo de emisión (RN-26.14, RN-26.30). */
export function SignersManager() {
  const tErrors = useTranslations("Errors");
  const [signers, setSigners] = useState<Signer[] | null>(null);
  const [required, setRequired] = useState<boolean | null>(null);
  const [dni, setDni] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [list, settings] = await Promise.all([listSigners(), retrieveSigningSettings()]);
      setSigners(list);
      setRequired(settings.signed_order_required);
    } catch (err) {
      setError(messageForError(err, tErrors));
      setSigners([]);
    }
  }, [tErrors]);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!/^\d{8}$/.test(dni)) {
      setError("El DNI debe tener 8 dígitos.");
      return;
    }
    try {
      await createSigner({ dni, full_name: fullName.trim() });
      setDni("");
      setFullName("");
      await load();
    } catch (err) {
      setError(messageForError(err, tErrors));
    }
  }

  async function handleDeactivate(signer: Signer) {
    try {
      await deactivateSigner(signer.dni);
      await load();
    } catch (err) {
      setError(messageForError(err, tErrors));
    }
  }

  async function handleToggle(next: boolean) {
    setError(null);
    try {
      const saved = await updateSigningSettings(next);
      setRequired(saved.signed_order_required);
    } catch (err) {
      setError(messageForError(err, tErrors));
    }
  }

  return (
    <div className="space-y-6">
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>Modo de emisión</CardTitle>
          <CardDescription>
            Con la exigencia activa, ninguna promoción emite certificados sin una orden firmada y autorizada.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={required ?? false}
              disabled={required === null}
              onChange={(event) => void handleToggle(event.target.checked)}
            />
            Exigir orden firmada para emitir
          </label>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Firmantes autorizados</CardTitle>
          <CardDescription>
            Solo estas personas pueden firmar órdenes de emisión con su DNIe.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleCreate} className="flex flex-wrap items-end gap-3">
            <div className="space-y-1">
              <Label htmlFor="signer-dni">DNI</Label>
              <Input
                id="signer-dni"
                inputMode="numeric"
                maxLength={8}
                value={dni}
                onChange={(event) => setDni(event.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="signer-name">Nombre completo</Label>
              <Input
                id="signer-name"
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
              />
            </div>
            <Button type="submit">Registrar firmante</Button>
          </form>

          {signers === null ? (
            <p className="text-sm text-muted-foreground">Cargando…</p>
          ) : signers.length === 0 ? (
            <p className="text-sm text-muted-foreground">Aún no hay firmantes registrados.</p>
          ) : (
            <ul className="divide-y rounded-md border">
              {signers.map((signer) => (
                <li key={signer.dni} className="flex items-center justify-between gap-3 p-3 text-sm">
                  <span>
                    <span className="font-medium">{signer.full_name}</span>{" "}
                    <span className="font-mono text-muted-foreground">{signer.dni}</span>
                    {!signer.active ? <span className="ml-2 text-muted-foreground">(inactivo)</span> : null}
                  </span>
                  {signer.active ? (
                    <ConfirmDialog
                      destructive
                      trigger={
                        <Button type="button" variant="ghost" size="sm" aria-label={`Quitar a ${signer.full_name}`}>
                          Quitar
                        </Button>
                      }
                      title="Quitar firmante"
                      description="Ya no podrá firmar órdenes nuevas. Sus firmas anteriores se conservan."
                      confirmLabel="Quitar firmante"
                      onConfirm={() => handleDeactivate(signer)}
                    />
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
