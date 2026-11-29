import js from "@eslint/js";
import globals from "globals";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist"] },
  {
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      ecmaVersion: 2022,
      globals: globals.browser,
    },
    plugins: {
      "react-hooks": reactHooks,
      "react-refresh": reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      // ADR-0082 D12: nothing the shell holds is persisted, and the browser never carries a
      // bearer token. The one allowed key is the sign-out outcome (see the override below).
      "no-restricted-globals": [
        "error",
        { name: "localStorage", message: "The shell persists nothing (ADR-0082 D12)." },
        { name: "sessionStorage", message: "Only signedOutRecord.ts may use sessionStorage." },
        { name: "indexedDB", message: "The shell persists nothing (ADR-0082 D12)." },
        { name: "caches", message: "The shell persists nothing (ADR-0082 D12)." },
      ],
      "no-restricted-properties": [
        "error",
        ...["localStorage", "sessionStorage", "indexedDB", "caches"].map((property) => ({
          object: "window",
          property,
          message: "The shell persists nothing (ADR-0082 D12).",
        })),
      ],
      "no-restricted-syntax": [
        "error",
        {
          selector: "Literal[value=/^authorization$/i]",
          message: "The shell never sends an Authorization header (S0002 AC5).",
        },
        {
          selector: "CallExpression[callee.name='fetch']",
          message: "Use apiRequest from shell/api/apiClient (the only fetch caller).",
        },
      ],
      "react-refresh/only-export-components": ["warn", { allowConstantExport: true }],
    },
  },
  {
    files: ["src/shell/session/signedOutRecord.ts"],
    rules: { "no-restricted-globals": "off" },
  },
  {
    files: ["src/shell/api/apiClient.ts"],
    rules: { "no-restricted-syntax": "off" },
  },
  {
    files: ["**/__tests__/**", "e2e/**", "scripts/**", "src/test-setup.ts"],
    rules: { "no-restricted-globals": "off", "no-restricted-syntax": "off" },
  },
  {
    files: ["src/shell/router.tsx", "src/shell/App.tsx", "src/shell/__tests__/**"],
    rules: { "react-refresh/only-export-components": "off" },
  },
);
