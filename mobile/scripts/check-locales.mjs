import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

import { createInstance } from 'i18next';

const codes = ['en', 'ta', 'ml', 'te', 'kn', 'hi'];
const translations = Object.fromEntries(await Promise.all(codes.map(async (code) => {
  const file = new URL(`../locales/${code}.json`, import.meta.url);
  return [code, JSON.parse(await readFile(file, 'utf8'))];
})));
const english = translations.en;
const keys = Object.keys(english).sort();
const variables = (message) => [...message.matchAll(/\{\{\s*(\w+)\s*\}\}/g)]
  .map((match) => match[1]).sort();

for (const code of codes) {
  const locale = translations[code];
  const missing = keys.filter((key) => !Object.hasOwn(locale, key));
  const extra = Object.keys(locale).filter((key) => !Object.hasOwn(english, key));
  assert.deepEqual(missing, [], `${code} missing keys: ${missing.join(', ')}`);
  assert.deepEqual(extra, [], `${code} extra keys: ${extra.join(', ')}`);
  for (const key of keys) {
    assert(typeof locale[key] === 'string' && locale[key].trim(), `${code}:${key} is empty or invalid`);
    assert.deepEqual(variables(locale[key]), variables(english[key]), `${code}:${key} interpolation mismatch`);
  }
}

const fallback = createInstance();
await fallback.init({
  lng: 'ta',
  fallbackLng: 'en',
  keySeparator: false,
  returnEmptyString: false,
  resources: { en: { translation: english }, ta: { translation: { 'common.continue': '' } } },
});
assert.equal(fallback.t('common.continue'), english['common.continue']);
assert.equal(fallback.t('language.title'), english['language.title']);
console.log(`${codes.length} locales, ${keys.length} matching keys, interpolation and English fallback verified.`);
