import { createBrowserRouter, type RouteObject } from "react-router";
import { Frame } from "./components/Frame";
import { Home } from "./pages/Home";
import { NotFound, SignedOut, SignInFailed, SignInUnavailable, TooManyAttempts } from "./pages/pages";
import { FlagGate } from "./routes/FlagGate";
import { LazyRoute } from "./routes/LazyRoute";
import { ROUTES } from "./routes/registry";

/** Pages that render without a session: the shell never calls `GET /session` for them. */
export const PUBLIC_PATHS = new Set([
  "/signed-out",
  "/sign-in-failed",
  "/sign-in-unavailable",
  "/too-many-attempts",
]);

export function buildRoutes(): RouteObject[] {
  return [
    { path: "/signed-out", element: <SignedOut /> },
    { path: "/sign-in-failed", element: <SignInFailed /> },
    { path: "/sign-in-unavailable", element: <SignInUnavailable /> },
    { path: "/too-many-attempts", element: <TooManyAttempts /> },
    {
      element: <Frame />,
      children: [
        { index: true, element: <Home /> },
        ...ROUTES.map((entry) => ({
          path: entry.path,
          element: (
            <FlagGate flagKey={entry.flagKey}>
              <LazyRoute load={entry.load} />
            </FlagGate>
          ),
        })),
        { path: "*", element: <NotFound /> },
      ],
    },
  ];
}

export function buildRouter() {
  return createBrowserRouter(buildRoutes());
}
