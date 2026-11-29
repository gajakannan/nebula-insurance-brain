import type { ReactNode } from "react";
import { NotFound } from "../pages/pages";
import { useSessionStore } from "../session/sessionStore";
import { flagOn } from "./registry";

// A fresh `{}` per read would make the store subscription loop once the session is cleared.
const NO_FLAGS: Record<string, boolean> = Object.freeze({});

export function FlagGate({ flagKey, children }: { flagKey: string | null; children: ReactNode }) {
  const flags = useSessionStore((s) => s.session?.flags ?? NO_FLAGS);
  return flagOn(flags, flagKey) ? <>{children}</> : <NotFound />;
}
