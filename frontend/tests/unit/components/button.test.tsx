import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Button } from "@/components/ui/button";

describe("Button", () => {
  it("renders its label as an accessible button", () => {
    render(<Button>Enviar</Button>);

    const button = screen.getByRole("button", { name: "Enviar" });
    expect(button).toBeInTheDocument();
  });

  it("applies the destructive variant", () => {
    render(<Button variant="destructive">Eliminar</Button>);

    const button = screen.getByRole("button", { name: "Eliminar" });
    expect(button.className).toContain("bg-destructive");
  });
});
