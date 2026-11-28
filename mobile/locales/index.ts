import { createInstance } from 'i18next';
import { initReactI18next, useTranslation } from 'react-i18next';

import type { LanguageCode } from '../src/types/api';
import en from './en.json';
import hi from './hi.json';
import kn from './kn.json';
import ml from './ml.json';
import ta from './ta.json';
import te from './te.json';

export type CopyKey = keyof typeof en;
const dictionaries = { en, ta, ml, te, kn, hi };

export const i18n = createInstance();
void i18n.use(initReactI18next).init({
  lng: 'en',
  fallbackLng: 'en',
  supportedLngs: Object.keys(dictionaries),
  initAsync: false,
  keySeparator: false,
  returnEmptyString: false,
  interpolation: { escapeValue: false },
  react: { useSuspense: false },
  resources: Object.fromEntries(
    Object.entries(dictionaries).map(([locale, translation]) => [locale, { translation }]),
  ),
});

export function useCopy(language?: LanguageCode) {
  const { t } = useTranslation(undefined, { i18n, lng: language });
  return (key: CopyKey, values: Record<string, number | string> = {}): string => t(key, values);
}

export function languageTextProps(locale: string) {
  return { accessibilityLanguage: locale, lang: locale };
}
