import { useNavigate } from "react-router";
import { useTranslation } from "react-i18next";
import { Button } from "../../ui/Button";
import { Dialog } from "../../ui/Dialog";
import { discardQueue, useBlockedQueue } from "../session/blockedQueue";
import { cancelBlocked, signInOnThisPage, startReauth, submitBlocked } from "../session/reauth";
import { signOut } from "../session/signOut";
import { SessionExpiredError } from "../api/apiClient";

/** Session ended mid-work (S0004): the page and its input stay where they are. Nothing blocked
 * is sent until the person signs in again and chooses "Submit now" for it. */
export default function SessionExpiredDialog() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const phase = useBlockedQueue((s) => s.phase);
  const popupFailed = useBlockedQueue((s) => s.popupFailed);
  const mutations = useBlockedQueue((s) => s.mutations);

  if (phase === "reconfirm") {
    return (
      <Dialog open title={t("session.reconfirmTitle")} description={t("session.reconfirmBody")} required>
        <ul className="space-y-3">
          {mutations.map((m) => (
            <li key={m.id} className="rounded border border-border p-3">
              <p className="font-semibold">{m.label}</p>
              <p className="text-sm text-text-muted">{t("session.notSubmitted")}</p>
              <div className="mt-2 flex gap-2">
                <Button onClick={() => void submitBlocked(m.id)}>{t("session.submitNow")}</Button>
                <Button variant="secondary" onClick={() => cancelBlocked(m.id)}>
                  {t("session.cancel")}
                </Button>
              </div>
            </li>
          ))}
        </ul>
      </Dialog>
    );
  }

  const discard = async () => {
    discardQueue(new SessionExpiredError());
    await signOut((path) => void navigate(path));
  };

  return (
    <Dialog
      open={phase === "expired" || phase === "popup"}
      title={t("session.expiredTitle")}
      description={t("session.expiredBody")}
      required
    >
      {phase === "popup" && !popupFailed && (
        <p role="status" className="mb-3 text-text-muted">
          {t("session.waitingPopup")}
        </p>
      )}
      {popupFailed && (
        <p className="mb-3 rounded bg-warning-surface p-3 text-warning-text">
          {t("session.signInHereWarning")}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        {popupFailed ? (
          <Button onClick={signInOnThisPage}>{t("session.signInHere")}</Button>
        ) : (
          <Button onClick={() => startReauth()} disabled={phase === "popup"}>
            {t("session.signInAgain")}
          </Button>
        )}
        <Button variant="secondary" onClick={() => void discard()}>
          {t("session.discardAndSignOut")}
        </Button>
      </div>
    </Dialog>
  );
}
