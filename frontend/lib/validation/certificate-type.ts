import { z } from "zod";

export const certificateTypeSchema = z.object({
  code: z
    .string()
    .trim()
    .min(1)
    .max(32)
    .regex(/^[A-Za-z0-9_-]+$/),
  name: z.string().trim().min(1).max(120),
  description: z.string().trim().max(500).optional(),
  active: z.boolean(),
});

export type CertificateTypeFormValues = z.infer<typeof certificateTypeSchema>;
