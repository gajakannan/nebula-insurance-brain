import { create } from "zustand";

export type Settled = { ok: true; value: unknown } | { ok: false; error: unknown };

/** A state-changing request that the session expiry stopped before the server received it.
 * It is held in memory only (label, method, path, body) and is sent only on an explicit
 * "Submit now" after re-authentication (S0004 AC1, AC3). */
export interface BlockedMutation {
  id: string;
  label: string;
  method: string;
  path: string;
  body: unknown;
  /** Sends the request again with the new session's CSRF token. */
  run: () => Promise<unknown>;
  onSettled: Array<(result: Settled) => void>;
}

export interface PendingRead {
  id: string;
  retry: () => Promise<unknown>;
  resolve: (value: unknown) => void;
  reject: (error: unknown) => void;
}

export type Phase = "closed" | "expired" | "popup" | "reconfirm";

interface QueueState {
  phase: Phase;
  popupFailed: boolean;
  mutations: BlockedMutation[];
  reads: PendingRead[];
  open: () => void;
  setPhase: (phase: Phase, popupFailed?: boolean) => void;
  addMutation: (entry: BlockedMutation) => void;
  addRead: (entry: PendingRead) => void;
  removeMutation: (id: string) => void;
  clear: () => void;
}

export const useBlockedQueue = create<QueueState>((set) => ({
  phase: "closed",
  popupFailed: false,
  mutations: [],
  reads: [],
  open: () => set((s) => (s.phase === "closed" ? { phase: "expired" } : s)),
  setPhase: (phase, popupFailed = false) => set({ phase, popupFailed }),
  addMutation: (entry) => set((s) => ({ mutations: [...s.mutations, entry] })),
  addRead: (entry) => set((s) => ({ reads: [...s.reads, entry] })),
  removeMutation: (id) => set((s) => ({ mutations: s.mutations.filter((m) => m.id !== id) })),
  clear: () => set({ phase: "closed", popupFailed: false, mutations: [], reads: [] }),
}));

/** Work is discarded, not retried: reads fail with `reason`, mutations are dropped unsent. */
export function discardQueue(reason: unknown): void {
  const { reads, mutations } = useBlockedQueue.getState();
  for (const read of reads) read.reject(reason);
  for (const mutation of mutations) mutation.onSettled.forEach((cb) => cb({ ok: false, error: reason }));
  useBlockedQueue.getState().clear();
}
