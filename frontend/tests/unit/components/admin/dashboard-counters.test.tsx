import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi, type Mock } from "vitest";

vi.mock("@/lib/api/resources", () => ({
  listCertificateTypes: vi.fn(),
  listEnrollments: vi.fn(),
  listCertificates: vi.fn(),
}));

import { DashboardCounters } from "@/components/admin/dashboard-counters";
import {
  listCertificateTypes,
  listCertificates,
  listEnrollments,
} from "@/lib/api/resources";
import { renderWithIntl } from "@/tests/unit/test-utils";

beforeEach(() => {
  vi.clearAllMocks();
});

describe("DashboardCounters", () => {
  it("muestra los contadores de la API", async () => {
    (listCertificateTypes as unknown as Mock).mockResolvedValue({
      count: 3,
      results: [],
    });
    (listEnrollments as unknown as Mock).mockResolvedValue({
      count: 5,
      results: [],
    });
    (listCertificates as unknown as Mock).mockResolvedValue({
      count: 7,
      results: [],
    });

    renderWithIntl(<DashboardCounters />);

    expect(
      await screen.findByTestId("counter-certificate-types"),
    ).toHaveTextContent("3");
    expect(screen.getByTestId("counter-enrollments")).toHaveTextContent("5");
    expect(screen.getByTestId("counter-certificates")).toHaveTextContent("7");
  });
});
