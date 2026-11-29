import type { TFunction } from "i18next";

export function shortId(id: string): string {
  return id.slice(0, 8);
}

export function displayName(
  name: string | null,
  kind: "tenant" | "knowledgeBase",
  id: string,
  t: TFunction,
): string {
  if (name) return name;
  return t(kind === "tenant" ? "home.unnamedTenant" : "home.unnamedKnowledgeBase", {
    id: shortId(id),
  });
}
