import { z } from "zod";

// El `code` lo genera el servidor (`CT-YYYY-NNNN`, ADR-019); no se pide al usuario.
export const certificateTypeSchema = z.object({
  name: z.string().trim().min(1).max(120),
  description: z.string().trim().max(500).optional(),
  active: z.boolean(),
});

export type CertificateTypeFormValues = z.infer<typeof certificateTypeSchema>;
