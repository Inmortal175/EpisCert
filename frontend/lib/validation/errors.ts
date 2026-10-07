import { z } from "zod";

export type ValidationTranslator = (
  key: "required" | "tooShort" | "tooLong" | "email" | "invalid",
) => string;

export function mapZodIssues<TField extends string>(
  error: z.ZodError,
  t: ValidationTranslator,
): Partial<Record<TField, string>> {
  const result: Partial<Record<TField, string>> = {};
  for (const issue of error.issues) {
    const field = issue.path[0];
    if (typeof field !== "string" || result[field as TField]) {
      continue;
    }
    result[field as TField] = messageFor(issue, t);
  }
  return result;
}

function messageFor(issue: z.ZodIssue, t: ValidationTranslator): string {
  switch (issue.code) {
    case z.ZodIssueCode.too_small:
      return issue.minimum === 1 ? t("required") : t("tooShort");
    case z.ZodIssueCode.too_big:
      return t("tooLong");
    case z.ZodIssueCode.invalid_string:
      return issue.validation === "email" ? t("email") : t("invalid");
    case z.ZodIssueCode.invalid_type:
      return t("required");
    default:
      return t("invalid");
  }
}
