import { z } from "zod";

export const enrollmentSchema = z.object({
  certificate_type_id: z.string().uuid(),
  name: z.string().trim().min(1).max(120),
  issue_date: z.string().trim().optional(),
});

export type EnrollmentFormValues = z.infer<typeof enrollmentSchema>;
