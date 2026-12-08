import * as React from "react";

import { Button, type ButtonProps } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/**
 * Botón de solo ícono con tooltip (RN-06.12, T-242).
 *
 * `label` es a la vez el nombre accesible (`aria-label`) y el texto del
 * tooltip, que aparece al pasar el puntero o al recibir el foco del teclado.
 * El tooltip vive en el envoltorio: también se ve sobre botones deshabilitados
 * (útil para saber qué haría el botón cuando no hay selección).
 */
export interface IconButtonProps extends Omit<ButtonProps, "aria-label"> {
  label: string;
  /** Lado del tooltip respecto al botón. */
  side?: "top" | "bottom";
}

export const IconButton = React.forwardRef<HTMLButtonElement, IconButtonProps>(
  ({ label, side = "bottom", variant = "ghost", size = "icon", className, children, ...props }, ref) => {
    // Sin aria-describedby: el tooltip repite el aria-label y se leería dos veces.
    return (
      <span className="group relative inline-flex">
        <Button
          ref={ref}
          type="button"
          variant={variant}
          size={size}
          aria-label={label}
          className={className}
          {...props}
        >
          {children}
        </Button>
        <span
          role="tooltip"
          aria-hidden="true"
          className={cn(
            "pointer-events-none absolute left-1/2 z-50 -translate-x-1/2 whitespace-nowrap rounded-md bg-foreground px-2 py-1 text-xs text-background opacity-0 shadow transition-opacity duration-150",
            "group-hover:opacity-100 group-focus-within:opacity-100",
            side === "bottom" ? "top-full mt-1" : "bottom-full mb-1",
          )}
        >
          {label}
        </span>
      </span>
    );
  },
);
IconButton.displayName = "IconButton";
