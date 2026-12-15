// Consumidor de Cloudflare Queues (ADR-028): solo llama al backend. La lógica
// de emisión, los trozos y el bloqueo viven en Django (RN-09.20, RN-09.21).
export interface ConsumerEnv {
  BACKEND_URL: string;
  QUEUE_SECRET: string;
  EDGE_SECRET?: string;
}

export interface JobMessage {
  body: { enrollment_id: string };
  ack(): void;
  retry(options: { delaySeconds: number }): void;
}

type Send = (url: string, init: RequestInit) => Promise<Response>;

const RETRY_SECONDS = 60;

export async function consume(
  batch: { messages: readonly JobMessage[] },
  env: ConsumerEnv,
  send: Send,
): Promise<void> {
  const url = `${env.BACKEND_URL.replace(/\/+$/, "")}/api/v1/internal/issuance-jobs`;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-Queue-Secret": env.QUEUE_SECRET,
  };
  if (env.EDGE_SECRET) headers["X-Edge-Secret"] = env.EDGE_SECRET;

  for (const message of batch.messages) {
    try {
      const response = await send(url, {
        method: "POST",
        headers,
        body: JSON.stringify({ enrollment_id: message.body.enrollment_id }),
      });
      if (response.ok) {
        message.ack();
        continue;
      }
    } catch (error) {
      console.error("issuance job request failed", error);
    }
    message.retry({ delaySeconds: RETRY_SECONDS });
  }
}

const consumer = {
  queue: (batch: { messages: readonly JobMessage[] }, env: ConsumerEnv) =>
    consume(batch, env, (url, init) => fetch(url, init)),
};

export default consumer;
