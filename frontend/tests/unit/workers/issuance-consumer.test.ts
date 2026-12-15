// Consumidor de Cloudflare Queues (RF-09, RN-09.21, T-290).
import { describe, expect, it, vi } from "vitest";

import { consume } from "@/workers/issuance-consumer";

const env = {
  BACKEND_URL: "https://api.example.pe/",
  QUEUE_SECRET: "queue-secret",
  EDGE_SECRET: "edge-secret",
};

function message() {
  return { body: { enrollment_id: "abc" }, ack: vi.fn(), retry: vi.fn() };
}

describe("issuance consumer", () => {
  it("calls the internal endpoint with both secrets and acks a 2xx answer", async () => {
    const send = vi.fn().mockResolvedValue(new Response("{}", { status: 200 }));
    const msg = message();

    await consume({ messages: [msg] }, env, send);

    expect(send).toHaveBeenCalledWith("https://api.example.pe/api/v1/internal/issuance-jobs", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Queue-Secret": "queue-secret",
        "X-Edge-Secret": "edge-secret",
      },
      body: JSON.stringify({ enrollment_id: "abc" }),
    });
    expect(msg.ack).toHaveBeenCalled();
    expect(msg.retry).not.toHaveBeenCalled();
  });

  it.each([409, 503, 403])("retries later when the backend answers %i", async (status) => {
    const send = vi.fn().mockResolvedValue(new Response("{}", { status }));
    const msg = message();

    await consume({ messages: [msg] }, env, send);

    expect(msg.retry).toHaveBeenCalledWith({ delaySeconds: 60 });
    expect(msg.ack).not.toHaveBeenCalled();
  });

  it("retries when the backend cannot be reached and continues with the rest", async () => {
    const send = vi
      .fn()
      .mockRejectedValueOnce(new Error("network"))
      .mockResolvedValue(new Response("{}", { status: 200 }));
    const first = message();
    const second = message();
    vi.spyOn(console, "error").mockImplementation(() => {});

    await consume({ messages: [first, second] }, env, send);

    expect(first.retry).toHaveBeenCalled();
    expect(second.ack).toHaveBeenCalled();
  });
});
