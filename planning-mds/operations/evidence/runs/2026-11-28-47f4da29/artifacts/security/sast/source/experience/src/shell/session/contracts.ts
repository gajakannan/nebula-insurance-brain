import Ajv2020 from "ajv/dist/2020";
import logoutSchema from "../../generated/contracts/v1/logout-result-v1.schema.json";
import sessionSchema from "../../generated/contracts/v1/browser-session-v1.schema.json";
import type { BrowserSession, LogoutResult } from "./types";

// Same options and formats as the generated contract bundle (scripts/contracts/runtime.mjs).
const ajv = new Ajv2020({
  strictSchema: true,
  strictNumbers: true,
  strictTypes: false,
  strictRequired: false,
  allowUnionTypes: true,
  allErrors: false,
  validateFormats: true,
  useDefaults: false,
  coerceTypes: false,
  removeAdditional: false,
  ownProperties: true,
});
// The profile allows exactly four formats (scripts/contracts/profile.yaml); registering them
// here, instead of loading all of ajv-formats, keeps the entry chunk inside its budget.
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const DATE = /^\d{4}-\d{2}-\d{2}$/;
const DATE_TIME = /^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})$/;
ajv.addFormat("uuid", (value: string) => UUID.test(value));
ajv.addFormat("date", (value: string) => DATE.test(value) && !Number.isNaN(Date.parse(value)));
ajv.addFormat("date-time", (value: string) => DATE_TIME.test(value) && !Number.isNaN(Date.parse(value)));
ajv.addFormat("uri-reference", (value: string) => value.length > 0 && !/[\s<>"\\^`{|}]/.test(value));

const validateSession = ajv.compile<BrowserSession>(sessionSchema);
const validateLogout = ajv.compile<LogoutResult>(logoutSchema);

/** A body that fails the contract is a load failure (retryable), never "signed out". */
export function parseBrowserSession(body: unknown): BrowserSession | null {
  return validateSession(body) ? body : null;
}

export function parseLogoutResult(body: unknown): LogoutResult | null {
  return validateLogout(body) ? body : null;
}
