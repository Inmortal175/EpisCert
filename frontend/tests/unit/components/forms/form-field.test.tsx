import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FormField } from "@/components/forms/form-field";
import { Input } from "@/components/ui/input";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("FormField", () => {
  it("asocia la etiqueta con el control", () => {
    renderWithIntl(
      <FormField id="name" label="Nombre">
        <Input id="name" />
      </FormField>,
    );

    expect(screen.getByLabelText("Nombre")).toBeInTheDocument();
  });

  it("muestra el mensaje de error", () => {
    renderWithIntl(
      <FormField id="name" label="Nombre" error="Este campo es obligatorio.">
        <Input id="name" />
      </FormField>,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(
      "Este campo es obligatorio.",
    );
  });
});
