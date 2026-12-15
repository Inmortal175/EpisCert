"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslations } from "next-intl";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { messageForError } from "@/lib/api/hooks/use-api-error";
import {
  createIssuanceOrder,
  issuanceOrderPdfUrl,
  listIssuanceOrders,
  listSigners,
  uploadOrderSignature,
  voidIssuanceOrder,
  type IssuanceOrder,
  type Signer,
} from "@/lib/api/resources";

const STATE_LABEL: Record<IssuanceOrder["state"], string> = {
  awaiting_signatures: "Esperando firmas",
  authorized: "Autorizada",
  void: "Anulada",
};

const STATE_VARIANT: Record<IssuanceOrder["state"], "secondary" | "success" | "destructive"> = {
  awaiting_signatures: "secondary",
  authorized: "success",
  void: "destructive",
};

/** Orden de emisión de una promoción: crear, descargar, subir firmas y anular (RN-26). */
export function OrderPanel({ enrollmentId }: { enrollmentId: string }) {
  const tErrors = useTranslations("Errors");
  const [orders, setOrders] = useState<IssuanceOrder[] | null>(null);
  const [signatures, setSignatures] = useState(1);
  const [designated, setDesignated] = useState<(string | null)[]>([null, null, null, null]);
  const [signers, setSigners] = useState<Signer[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    // Sin la lista la orden se crea igual, con los espacios abiertos a cualquier firmante.
    listSigners()
      .then((all) => setSigners(all.filter((signer) => signer.active)))
      .catch(() => setSigners([]));
  }, []);

  const load = useCallback(async () => {
    try {
      setOrders(await listIssuanceOrders(enrollmentId));
    } catch (err) {
      setError(messageForError(err, tErrors));
      setOrders([]);
    }
  }, [enrollmentId, tErrors]);

  useEffect(() => {
    void load();
  }, [load]);

  async function run(action: () => Promise<IssuanceOrder>) {
    setBusy(true);
    setError(null);
    try {
      const updated = await action();
      setOrders((current) => {
        const rest = (current ?? []).filter((order) => order.id !== updated.id);
        return [updated, ...rest].sort((a, b) => (b.created_at ?? "").localeCompare(a.created_at ?? ""));
      });
    } catch (err) {
      setError(messageForError(err, tErrors));
    } finally {
      setBusy(false);
    }
  }

  const hasLiveOrder = (orders ?? []).some((order) => order.state !== "void");

  return (
    <Card>
      <CardHeader>
        <CardTitle>Orden de emisión</CardTitle>
        <CardDescription>
          Un PDF con el resumen de la promoción, firmado con DNIe por quienes autorizan la emisión.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <p role="note" className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
          Limitación: los certificados no llevan firma digital propia, por lo que Adobe Acrobat no mostrará
          una firma en ellos. La firma con DNIe se aplica solo a la orden de emisión; cada certificado se
          comprueba con su código QR.
        </p>

        {error ? (
          <p role="alert" className="text-sm text-destructive">
            {error}
          </p>
        ) : null}

        {orders === null ? <p className="text-sm text-muted-foreground">Cargando…</p> : null}

        {orders !== null && !hasLiveOrder ? (
          <div className="flex flex-wrap items-end gap-3">
            <div className="space-y-1">
              <Label htmlFor="order-signatures">Firmas requeridas</Label>
              <select
                id="order-signatures"
                className="h-9 rounded-md border border-input bg-transparent px-2 text-sm"
                value={signatures}
                onChange={(event) => setSignatures(Number(event.target.value))}
              >
                {[1, 2, 3, 4].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
            {designated.slice(0, signatures).map((dni, index) => (
              <div key={index} className="space-y-1">
                <Label htmlFor={`order-designated-${index}`}>{`Firmante designado ${index + 1}`}</Label>
                <select
                  id={`order-designated-${index}`}
                  className="h-9 rounded-md border border-input bg-transparent px-2 text-sm"
                  value={dni ?? ""}
                  onChange={(event) =>
                    setDesignated((current) =>
                      current.map((value, i) => (i === index ? event.target.value || null : value)),
                    )
                  }
                >
                  <option value="">Cualquiera registrado</option>
                  {signers.map((signer) => (
                    <option key={signer.dni} value={signer.dni}>
                      {signer.full_name}
                    </option>
                  ))}
                </select>
              </div>
            ))}
            <Button
              type="button"
              disabled={busy}
              onClick={() =>
                run(() => createIssuanceOrder(enrollmentId, designated.slice(0, signatures)))
              }
            >
              Crear orden de emisión
            </Button>
          </div>
        ) : null}

        {(orders ?? []).map((order) => (
          <OrderCard key={order.id} order={order} busy={busy} run={run} />
        ))}
      </CardContent>
    </Card>
  );
}

function OrderCard({
  order,
  busy,
  run,
}: {
  order: IssuanceOrder;
  busy: boolean;
  run: (action: () => Promise<IssuanceOrder>) => Promise<void>;
}) {
  const [voiding, setVoiding] = useState(false);
  const [reason, setReason] = useState("");

  return (
    <div className="space-y-3 rounded-md border p-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="font-mono text-sm">{order.code}</span>
        <Badge variant={STATE_VARIANT[order.state]}>{STATE_LABEL[order.state]}</Badge>
        <span className="text-sm text-muted-foreground">
          {`${order.signed} de ${order.required_signatures} firmas`}
        </span>
        <span className="text-sm text-muted-foreground">{order.participants_count} participantes</span>
      </div>

      <ul className="space-y-1 text-sm">
        {order.slots.map((slot) => (
          <li key={slot.number}>
            {slot.role ?? `Firmante ${slot.number}`}:{" "}
            {slot.signature ? (
              <span>Firmó {slot.signature.signer_name}</span>
            ) : (
              <span className="text-muted-foreground">
                pendiente{slot.designated_name ? ` (${slot.designated_name})` : ""}
              </span>
            )}
          </li>
        ))}
      </ul>

      {order.state === "void" && order.void_reason ? (
        <p className="text-sm text-muted-foreground">Motivo: {order.void_reason}</p>
      ) : null}

      {order.state !== "void" ? (
        <div className="flex flex-wrap items-end gap-3">
          <a
            href={issuanceOrderPdfUrl(order.id)}
            download
            className="inline-flex h-9 items-center rounded-md border px-3 text-sm hover:bg-accent"
          >
            Descargar PDF
          </a>

          {order.state === "awaiting_signatures" ? (
            <div className="space-y-1">
              <Label htmlFor={`signed-${order.id}`}>PDF firmado</Label>
              <Input
                id={`signed-${order.id}`}
                type="file"
                accept="application/pdf"
                disabled={busy}
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) {
                    void run(() => uploadOrderSignature(order.id, file));
                    event.target.value = "";
                  }
                }}
              />
            </div>
          ) : null}

          {!voiding ? (
            <Button type="button" variant="outline" onClick={() => setVoiding(true)}>
              Anular orden
            </Button>
          ) : null}
        </div>
      ) : null}

      {voiding ? (
        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <Label htmlFor={`reason-${order.id}`}>Motivo</Label>
            <Input
              id={`reason-${order.id}`}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
            />
          </div>
          <Button
            type="button"
            variant="destructive"
            disabled={busy || reason.trim() === ""}
            onClick={() => run(() => voidIssuanceOrder(order.id, reason.trim()))}
          >
            Confirmar anulación
          </Button>
          <Button type="button" variant="ghost" onClick={() => setVoiding(false)}>
            Cancelar
          </Button>
        </div>
      ) : null}
    </div>
  );
}
