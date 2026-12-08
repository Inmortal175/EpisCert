import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AdminNav } from "@/components/admin/admin-nav";
import { renderWithIntl } from "@/tests/unit/test-utils";

describe("AdminNav", () => {
  // RN-25.20
  it("links_to_institution_identity_from_sidebar", () => {
    renderWithIntl(<AdminNav pathname="/admin" />);

    expect(screen.getByRole("link", { name: "Identidad" })).toHaveAttribute(
      "href",
      "/admin/settings/institution",
    );
  });
});
