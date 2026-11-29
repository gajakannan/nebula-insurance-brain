import { lazy, Suspense, useEffect, useState } from "react";
import { serverNow, useSessionStore } from "../session/sessionStore";

// The dialog (and the Radix runtime behind it) loads only when a warning is due.
const IdleDialog = lazy(() => import("./IdleDialog"));

/** Shown from `idle_expires_at − idle_warning_seconds`, measured on the server's clock
 * (S0003 AC6). "Stay signed in" sends one user-initiated session read (no background header). */
export function IdleWarning() {
  const session = useSessionStore((s) => s.session);
  const [now, setNow] = useState(serverNow());

  useEffect(() => {
    const timer = setInterval(() => setNow(serverNow()), 1000);
    return () => clearInterval(timer);
  }, []);

  if (!session) return null;
  const remaining = Math.ceil((Date.parse(session.session.idle_expires_at) - now) / 1000);
  if (remaining <= 0 || remaining > session.session.idle_warning_seconds) return null;
  return (
    <Suspense fallback={null}>
      <IdleDialog remaining={remaining} />
    </Suspense>
  );
}
