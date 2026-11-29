import { Component, lazy, Suspense, useMemo, useState, type ComponentType, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { RouteLoadError } from "../pages/pages";

class LoadBoundary extends Component<
  { children: ReactNode; onRetry: () => void },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (this.state.failed) {
      return (
        <RouteLoadError
          onRetry={() => {
            this.setState({ failed: false });
            this.props.onRetry();
          }}
        />
      );
    }
    return this.props.children;
  }
}

/** Loads a route module on demand inside the frame. A failed import renders the retry screen
 * while the rest of the shell keeps working (S0007 AC2). */
export function LazyRoute({ load }: { load: () => Promise<{ default: ComponentType }> }) {
  const { t } = useTranslation();
  const [attempt, setAttempt] = useState(0);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const Page = useMemo(() => lazy(load), [load, attempt]);
  return (
    <LoadBoundary onRetry={() => setAttempt((n) => n + 1)}>
      <Suspense fallback={<p role="status">{t("app.loading")}</p>}>
        <Page />
      </Suspense>
    </LoadBoundary>
  );
}
