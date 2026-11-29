import { useTranslation } from "react-i18next";
import { Button } from "../../ui/Button";
import { Dialog } from "../../ui/Dialog";
import { refreshSession } from "../session/sessionService";

export default function IdleDialog({ remaining }: { remaining: number }) {
  const { t } = useTranslation();
  return (
    <Dialog
      open
      title={t("session.idleTitle")}
      description={t("session.idleBody", { seconds: remaining })}
      onOpenChange={() => undefined}
    >
      <Button onClick={() => void refreshSession()}>{t("session.stay")}</Button>
    </Dialog>
  );
}
