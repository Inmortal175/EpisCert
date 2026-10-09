import { z } from "zod";

export const FONT_FAMILIES = [
  "Helvetica",
  "Times-Roman",
  "Courier",
  "DejaVu Sans",
] as const;

export const ALIGNMENTS = ["left", "center", "right", "justify"] as const;
export const VALIGNMENTS = ["top", "middle", "bottom"] as const;
export const OVERFLOWS = ["clip", "shrink", "wrap"] as const;

export const COLOR_HEX_REGEX = /^#[0-9a-fA-F]{6}$/;

export type FontFamily = (typeof FONT_FAMILIES)[number];

export const paragraphFormatSchema = z.object({
  align: z.enum(ALIGNMENTS).default("left"),
  valign: z.enum(VALIGNMENTS).default("top"),
  font_family: z.enum(FONT_FAMILIES).default("Helvetica"),
  font_size_pt: z.number().min(4).max(144).default(12),
  color_hex: z.string().regex(COLOR_HEX_REGEX).default("#000000"),
  line_height: z.number().min(0.8).max(3).default(1.2),
  overflow: z.enum(OVERFLOWS).default("shrink"),
  uppercase: z.boolean().default(false),
  bold: z.boolean().default(false),
  italic: z.boolean().default(false),
  underline: z.boolean().default(false),
  prefix: z.string().max(50).default(""),
  suffix: z.string().max(50).default(""),
  date_format: z.string().max(30).default("dd/MM/yyyy"),
});

export type ParagraphFormatValues = z.infer<typeof paragraphFormatSchema>;

export const DEFAULT_PARAGRAPH_FORMAT: ParagraphFormatValues =
  paragraphFormatSchema.parse({ align: "center", valign: "middle" });

export const placementBaseSchema = z
  .object({
    page: z.number().int().min(1),
    x_ratio: z.number().min(0).max(1),
    y_ratio: z.number().min(0).max(1),
    w_ratio: z.number().gt(0).max(1),
    h_ratio: z.number().gt(0).max(1),
    z_index: z.number().int(),
    rotation: z.number().default(0),
  })
  .refine((values) => values.x_ratio + values.w_ratio <= 1, {
    path: ["w_ratio"],
    message: "El placement excede el ancho del lienzo.",
  })
  .refine((values) => values.y_ratio + values.h_ratio <= 1, {
    path: ["h_ratio"],
    message: "El placement excede el alto del lienzo.",
  });

export type PlacementBaseValues = z.infer<typeof placementBaseSchema>;
