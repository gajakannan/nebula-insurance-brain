import type { QueryClient } from "@tanstack/react-query";
import { create } from "zustand";

/** Cache hygiene (ADR-0082 D12, S0005 AC5): on sign-out, principal change, active
 * knowledge-base change or grant-revision change, abort every in-flight request, empty every
 * cache, reset resource stores, and only then let the new state render. */

const inFlight = new Set<AbortController>();
const resettables = new Set<() => void>();
let queryClient: QueryClient | null = null;

/** Route content is keyed by this epoch, so a reset remounts it with empty state. */
export const useHygieneEpoch = create<{ epoch: number }>(() => ({ epoch: 0 }));

export function bindQueryClient(client: QueryClient): void {
  queryClient = client;
}

export function registerRequest(controller: AbortController): () => void {
  inFlight.add(controller);
  return () => inFlight.delete(controller);
}

export function registerResettable(reset: () => void): () => void {
  resettables.add(reset);
  return () => resettables.delete(reset);
}

export async function resetHygiene(): Promise<void> {
  for (const controller of [...inFlight]) controller.abort();
  inFlight.clear();
  await queryClient?.cancelQueries();
  queryClient?.clear();
  for (const reset of [...resettables]) reset();
  useHygieneEpoch.setState((state) => ({ epoch: state.epoch + 1 }));
}
