import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import enUS from "./en-US.json";

export function initI18n(): typeof i18n {
  if (!i18n.isInitialized) {
    void i18n.use(initReactI18next).init({
      lng: "en-US",
      fallbackLng: "en-US",
      resources: { "en-US": { translation: enUS } },
      interpolation: { escapeValue: false },
      initAsync: false,
    });
  }
  return i18n;
}

export { i18n };
