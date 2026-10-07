"use client";

import { useTranslations } from "next-intl";

import {
  Card,
  CardContent,
  CardDescription,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useApiQuery } from "@/lib/api/hooks";
import {
  listCertificateTypes,
  listCertificates,
  listEnrollments,
} from "@/lib/api/resources";

export function DashboardCounters() {
  const t = useTranslations("Dashboard");

  const types = useApiQuery("dashboard:certificate-types", () =>
    listCertificateTypes({ pageSize: 1 }),
  );
  const enrollments = useApiQuery("dashboard:enrollments", () =>
    listEnrollments({ pageSize: 1 }),
  );
  const certificates = useApiQuery("dashboard:certificates", () =>
    listCertificates({ pageSize: 1 }),
  );

  const items = [
    { key: "certificateTypes", testId: "counter-certificate-types", query: types },
    { key: "enrollments", testId: "counter-enrollments", query: enrollments },
    { key: "certificates", testId: "counter-certificates", query: certificates },
  ] as const;

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      {items.map(({ key, testId, query }) => (
        <Card key={key}>
          <CardContent className="p-4">
            <CardDescription>{t(`counters.${key}`)}</CardDescription>
            {query.isLoading ? (
              <Skeleton className="mt-2 h-8 w-16" />
            ) : (
              <CardTitle
                data-testid={testId}
                className="mt-1 text-3xl tabular-nums"
              >
                {query.data?.count ?? 0}
              </CardTitle>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
