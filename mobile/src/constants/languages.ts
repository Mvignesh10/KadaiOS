import type { LanguageCode } from '@/types/api';

export interface LanguageOption {
  code: LanguageCode;
  locale: `${LanguageCode}-IN`;
  name: string;
  nativeName: string;
  character: string;
  surface: string;
}

const english: LanguageOption = {
  code: 'en', locale: 'en-IN', name: 'English', nativeName: 'English', character: 'A', surface: '#FFF0C4',
};

export const SUPPORTED_LANGUAGES: readonly LanguageOption[] = [
  { code: 'ta', locale: 'ta-IN', name: 'Tamil', nativeName: 'தமிழ்', character: 'அ', surface: '#DDF3DD' },
  english,
  { code: 'ml', locale: 'ml-IN', name: 'Malayalam', nativeName: 'മലയാളം', character: 'അ', surface: '#FFE1DC' },
  { code: 'te', locale: 'te-IN', name: 'Telugu', nativeName: 'తెలుగు', character: 'అ', surface: '#E3EEFF' },
  { code: 'kn', locale: 'kn-IN', name: 'Kannada', nativeName: 'ಕನ್ನಡ', character: 'ಅ', surface: '#EEE4FF' },
  { code: 'hi', locale: 'hi-IN', name: 'Hindi', nativeName: 'हिन्दी', character: 'अ', surface: '#D9F3ED' },
];

export function getLanguageOption(code?: string | null): LanguageOption {
  return SUPPORTED_LANGUAGES.find((option) => option.code === code) ?? english;
}
