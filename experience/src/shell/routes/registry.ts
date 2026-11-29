import type { ComponentType } from "react";

/** The route seam (S0007, ADR-0082 D12): each feature adds one entry here and nothing in the
 * session code. A route behind a flag that is off or unknown is "not found" and its module is
 * never requested. */
export interface RouteEntry {
  path: string;
  /** Feature flag from `GET /session` that must be on; `null` means always available. */
  flagKey: string | null;
  load: () => Promise<{ default: ComponentType }>;
  /** i18n key for a navigation link; routes with parameters have none. */
  navLabelKey?: string;
}

export const ROUTES: RouteEntry[] = [
  {
    path: "reviews/:reviewItemId",
    flagKey: "review-panel",
    load: () => import("../../features/review-panel/ReviewPanelRoute"),
  },
];

export function flagOn(flags: Record<string, boolean>, key: string | null): boolean {
  return key === null || flags[key] === true;
}

export function navigationEntries(flags: Record<string, boolean>): RouteEntry[] {
  return ROUTES.filter((entry) => entry.navLabelKey && flagOn(flags, entry.flagKey)).map((entry) => ({
    ...entry,
    path: `/${entry.path}`,
  }));
}
