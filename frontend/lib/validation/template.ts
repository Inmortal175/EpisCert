import { z } from "zod";

export const templateSchema = z.object({
  certificate_type_id: z.string().uuid(),
  name: z.string().trim().min(1).max(120),
  active: z.boolean(),
});

export type TemplateFormValues = z.infer<typeof templateSchema>;
