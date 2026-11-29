/** The one `sessionStorage` key the shell writes (ADR-0082 D7): the sign-out outcome only,
 * never a token, an identifier or any user input. */
const KEY = "nebula.signout";
export const END_SESSION_WINDOW_MS = 2 * 60 * 1000;

export interface SignedOutRecord {
  revocation: "succeeded" | "failed" | "not_attempted";
  end_session: "pending" | "failed";
  started_at: number;
}

export function writeSignedOutRecord(record: SignedOutRecord): void {
  sessionStorage.setItem(KEY, JSON.stringify(record));
}

export function readSignedOutRecord(): SignedOutRecord | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    if (!raw) return null;
    const value = JSON.parse(raw) as Partial<SignedOutRecord>;
    if (
      (value.revocation === "succeeded" ||
        value.revocation === "failed" ||
        value.revocation === "not_attempted") &&
      (value.end_session === "pending" || value.end_session === "failed") &&
      typeof value.started_at === "number"
    ) {
      return value as SignedOutRecord;
    }
  } catch {
    // an unreadable record is treated as absent
  }
  return null;
}

export function clearSignedOutRecord(): void {
  sessionStorage.removeItem(KEY);
}

/** A `pending` record older than two minutes found on any shell load means the browser never
 * came back from the identity provider (S0005 AC7: shown as "could not confirm"). */
export function isStalePending(record: SignedOutRecord, now = Date.now()): boolean {
  return record.end_session === "pending" && now - record.started_at > END_SESSION_WINDOW_MS;
}
