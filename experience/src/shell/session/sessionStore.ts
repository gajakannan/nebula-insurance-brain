import { create } from "zustand";
import type { BrowserSession } from "./types";

export type SessionStatus = "loading" | "ready" | "error" | "signed-out";

interface SessionState {
  status: SessionStatus;
  session: BrowserSession | null;
  /** Server time minus local time at the last read, so deadlines use the server's clock. */
  serverOffsetMs: number;
  /** In memory only: never written to any storage API (ADR-0082 D12). */
  setSession: (session: BrowserSession) => void;
  setStatus: (status: SessionStatus) => void;
  clear: (status: SessionStatus) => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  status: "loading",
  session: null,
  serverOffsetMs: 0,
  setSession: (session) =>
    set({
      status: "ready",
      session,
      serverOffsetMs: Date.parse(session.session.server_time) - Date.now(),
    }),
  setStatus: (status) => set({ status }),
  clear: (status) => set({ status, session: null }),
}));

export function serverNow(): number {
  return Date.now() + useSessionStore.getState().serverOffsetMs;
}
