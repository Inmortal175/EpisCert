import { z } from "zod";

export const revokeCertificateSchema = z.object({
  reason: z.string().trim().min(5).max(500),
});

export type RevokeCertificateFormValues = z.infer<
  typeof revokeCertificateSchema
>;
