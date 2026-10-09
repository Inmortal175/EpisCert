import { apiClient } from "@/lib/api-client";
import type { components } from "@/lib/types";

export type Person = components["schemas"]["PersonRead"];
export type PersonWrite = components["schemas"]["PersonWrite"];

export async function updatePerson(
  id: string,
  body: PersonWrite,
): Promise<Person> {
  const { data } = await apiClient.PATCH("/persons/{id}", {
    params: { path: { id } },
    body,
  });
  return data as Person;
}
