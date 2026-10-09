import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomeSearch } from "@/components/public/home-search";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("HomeSearch", () => {
  // RN-23.10: la tarjeta de búsqueda debe quedar por encima del hero
  it("posiciona la tarjeta de búsqueda por encima del hero (relative + z-10)", () => {
    const { container } = renderWithIntl(
      <HomeSearch themeSettings={{ logo_url: "/logo.svg" }} />,
    );

    // Contenedor que solapa el hero (-mt-8) y aloja la tarjeta de búsqueda
    const wrapper = container.querySelector(".-mt-8");
    expect(wrapper).not.toBeNull();
    expect(wrapper).toContainElement(screen.getByLabelText("DNI"));
    expect(wrapper).toHaveClass("relative");
    expect(wrapper).toHaveClass("z-10");
  });
});
