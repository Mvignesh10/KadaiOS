import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { AccessibilityInfo, useWindowDimensions } from 'react-native';

type Preferences = { largeText: boolean; reduceAnimations: boolean };
const defaults: Preferences = { largeText: false, reduceAnimations: false };
const storageKey = 'kadaios.accessibility';

type AccessibilitySettings = Preferences & {
  ready: boolean;
  textScale: number;
  reduceMotion: boolean;
  setPreference: (name: keyof Preferences, enabled: boolean) => Promise<void>;
};

const Context = createContext<AccessibilitySettings>({
  ...defaults, ready: false, textScale: 1, reduceMotion: true, setPreference: async () => {},
});

export function AccessibilityPreferencesProvider({ children }: { children: ReactNode }) {
  const [preferences, setPreferences] = useState(defaults);
  const [ready, setReady] = useState(false);
  const [systemReduceMotion, setSystemReduceMotion] = useState(true);
  const current = useRef(defaults);
  const writing = useRef(Promise.resolve());

  useEffect(() => {
    let mounted = true;
    let useInitialMotion = true;
    const subscription = AccessibilityInfo.addEventListener('reduceMotionChanged', (enabled) => {
      useInitialMotion = false;
      setSystemReduceMotion(enabled);
    });
    void AccessibilityInfo.isReduceMotionEnabled().then((enabled) => {
      if (mounted && useInitialMotion) setSystemReduceMotion(enabled);
    }).catch(() => {});
    void AsyncStorage.getItem(storageKey).then((value) => {
      if (!mounted || !value) return;
      const saved = JSON.parse(value) as Partial<Preferences> | null;
      current.current = { largeText: saved?.largeText === true, reduceAnimations: saved?.reduceAnimations === true };
      setPreferences(current.current);
    }).catch(() => {}).finally(() => { if (mounted) setReady(true); });
    return () => { mounted = false; subscription?.remove(); };
  }, []);

  function setPreference(name: keyof Preferences, enabled: boolean) {
    const save = writing.current.then(async () => {
      const next = { ...current.current, [name]: enabled };
      await AsyncStorage.setItem(storageKey, JSON.stringify(next));
      current.current = next;
      setPreferences(next);
    });
    writing.current = save.catch(() => {});
    return save;
  }

  return (
    <Context.Provider value={{
      ...preferences, ready, setPreference,
      textScale: preferences.largeText ? 1.25 : 1,
      reduceMotion: !ready || systemReduceMotion || preferences.reduceAnimations,
    }}>
      {children}
    </Context.Provider>
  );
}

export const useAccessibilityPreferences = () => useContext(Context);

export function useEffectiveFontScale() {
  return useWindowDimensions().fontScale * useAccessibilityPreferences().textScale;
}
