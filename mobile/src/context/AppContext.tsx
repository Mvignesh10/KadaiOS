import AsyncStorage from '@react-native-async-storage/async-storage';
import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { Platform } from 'react-native';

import { getLanguageOption } from '@/constants/languages';
import { i18n } from '@/locales';
import { api, ApiError } from '@/services/api';
import type {
  Account, BusinessPreferences, CreateShopPayload, Credentials, DashboardData, HealthStatus, LanguageCode, Shop,
} from '@/types/api';

const STORAGE_LANG_KEY = 'kadaios.preferred_language';
const STORAGE_DEMO_KEY = 'kadaios.demo_shop_id';

interface AppContextValue {
  initializing: boolean;
  loadingDashboard: boolean;
  error: boolean;
  health: HealthStatus | null;
  checkingHealth: boolean;
  publicDemo: boolean;
  demoShops: Shop[];
  preferredLanguage: LanguageCode;
  dashboard: DashboardData | null;
  account: Account | null;
  demoShopId: number | null;
  activeShop: Shop | null;
  canEnterWorkspace: boolean;
  refreshHealth: () => Promise<HealthStatus | null>;
  refreshDashboard: () => Promise<void>;
  selectLanguage: (language: LanguageCode) => Promise<void>;
  enterDemoShop: (shopId?: number) => Promise<void>;
  authenticate: (credentials: Credentials, ownerName?: string) => Promise<Account>;
  saveProfile: (payload: CreateShopPayload) => Promise<Shop>;
  savePreferences: (payload: BusinessPreferences) => Promise<void>;
  logout: () => Promise<void>;
  exitDemo: () => Promise<void>;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [initializing, setInitializing] = useState(true);
  const [loadingDashboard, setLoadingDashboard] = useState(false);
  const [error, setError] = useState(false);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [checkingHealth, setCheckingHealth] = useState(true);
  const [publicDemo, setPublicDemo] = useState(false);
  const [demoShops, setDemoShops] = useState<Shop[]>([]);
  const [preferredLanguage, setPreferredLanguage] = useState<LanguageCode>('en');
  const [account, setAccount] = useState<Account | null>(null);
  const [demoShopId, setDemoShopId] = useState<number | null>(null);
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const dashboardRequest = useRef(0);
  const healthRequest = useRef(0);
  const switchingDemo = useRef(false);
  const languageSync = useRef(Promise.resolve());

  const applyLanguage = useCallback(async (language: LanguageCode) => {
    await i18n.changeLanguage(language);
    setPreferredLanguage(language);
  }, []);

  const refreshHealth = useCallback(async (signal?: AbortSignal) => {
    const request = ++healthRequest.current;
    setCheckingHealth(true);
    const status = await api.getHealth(signal).catch(() => null);
    if (request === healthRequest.current && !signal?.aborted) {
      setHealth(status?.status === 'ok' && status.database === 'connected' ? status : null);
      if (status?.status === 'ok') setPublicDemo(status.public_demo === true);
      setCheckingHealth(false);
    }
    return status;
  }, []);

  const loadDashboard = useCallback(async (id: number, demo: boolean) => {
    if (demo && switchingDemo.current) return;
    const request = ++dashboardRequest.current;
    setLoadingDashboard(true);
    try {
      const data = await api.getDashboard(id, demo);
      if (request !== dashboardRequest.current) return;
      setDashboard(data);
      setError(false);
    } catch (cause) {
      if (request !== dashboardRequest.current) return;
      if (!demo && cause instanceof ApiError && cause.status === 401) {
        setAccount(null);
        setDashboard(null);
        void api.clearNativeSession().catch(() => {});
      }
      setError(true);
    } finally {
      if (request === dashboardRequest.current) setLoadingDashboard(false);
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    const sessionProbe = new AbortController();
    async function start() {
      const stored = Object.fromEntries(await AsyncStorage.multiGet([
        STORAGE_LANG_KEY, STORAGE_DEMO_KEY, 'kadaios.active_shop_id', 'kadaios.onboarding_completed',
      ]).catch(() => []));
      if (!mounted) return;
      await applyLanguage(getLanguageOption(stored[STORAGE_LANG_KEY]).code);
      const timeout = setTimeout(() => sessionProbe.abort(), 5000);
      const sessionProbeResult = api.me(sessionProbe.signal).catch((cause) => {
        if (cause instanceof ApiError && cause.status === 401) {
          void api.clearNativeSession().catch(() => {});
        }
        return null;
      });
      const [session, status] = await Promise.all([
        sessionProbeResult,
        Platform.OS === 'web' ? refreshHealth(sessionProbe.signal) : null,
      ]).finally(() => clearTimeout(timeout));
      if (!mounted) return;
      if (session && !status?.public_demo) {
        setAccount(session);
        if (!stored[STORAGE_LANG_KEY] && session.profile) {
          await applyLanguage(session.preferences?.preferred_language ?? session.profile.preferred_language);
        }
        if (session.profile && session.preferences) void loadDashboard(session.profile.id, false);
      } else {
        const savedDemo = Number(stored[STORAGE_DEMO_KEY] ??
          (stored['kadaios.onboarding_completed'] === '1' ? stored['kadaios.active_shop_id'] : null));
        if (savedDemo > 0) {
          const shops = await api.listShops().catch(() => []);
          if (!mounted) return;
          setDemoShops(shops);
          if (shops.some((shop) => shop.id === savedDemo)) {
            setDemoShopId(savedDemo);
            void loadDashboard(savedDemo, true);
          }
        }
      }
      if (mounted) setInitializing(false);
    }
    void start();
    return () => { mounted = false; sessionProbe.abort(); };
  }, [applyLanguage, loadDashboard, refreshHealth]);

  const activeShopId = account?.profile?.id ?? demoShopId;
  const inDemo = !account;
  const canEnterWorkspace = account ? !!(account.profile && account.preferences) : demoShopId !== null;
  const activeShop = account ? account.profile
    : (dashboard?.shop.id === demoShopId ? dashboard?.shop : demoShops.find((shop) => shop.id === demoShopId)) ?? null;
  const refreshDashboard = useCallback(async () => {
    if (activeShopId) await loadDashboard(activeShopId, inDemo);
  }, [activeShopId, inDemo, loadDashboard]);

  const selectLanguage = async (language: LanguageCode) => {
    await AsyncStorage.setItem(STORAGE_LANG_KEY, language);
    await applyLanguage(language);
    if (account?.profile) {
      const ownerId = account.user.id;
      setAccount((current) => current?.user.id === ownerId && current.profile ? {
        ...current,
        profile: { ...current.profile, preferred_language: language },
        preferences: current.preferences && { ...current.preferences, preferred_language: language },
      } : current);
      languageSync.current = languageSync.current.then(() => api.saveBusinessLanguage(language)).catch(() => {});
      await languageSync.current;
    }
  };

  const enterDemoShop = async (shopId?: number) => {
    if (account) return;
    if (switchingDemo.current) throw new ApiError(409, 'shop_switch_pending');
    switchingDemo.current = true;
    const request = ++dashboardRequest.current;
    try {
      const shops = demoShops.length ? demoShops : await api.listShops();
      const shop = shopId ? shops.find((item) => item.id === shopId) : shops[0];
      if (!shop) throw new ApiError(404, 'shop_not_found');
      const data = await api.getDashboard(shop.id, true);
      const explicitSwitch = shopId !== undefined && shopId !== demoShopId;
      const savedLanguage = await AsyncStorage.getItem(STORAGE_LANG_KEY);
      if (request !== dashboardRequest.current) return;
      if (explicitSwitch || !savedLanguage) {
        await AsyncStorage.multiSet([[STORAGE_DEMO_KEY, String(shop.id)], [STORAGE_LANG_KEY, data.language_code]]);
        await applyLanguage(data.language_code);
      } else {
        await AsyncStorage.setItem(STORAGE_DEMO_KEY, String(shop.id));
      }
      if (request !== dashboardRequest.current) return;
      setDemoShops(shops);
      setDemoShopId(shop.id);
      setDashboard(data);
      setError(false);
    } catch (cause) {
      if (demoShopId && request === dashboardRequest.current) setError(true);
      throw cause;
    } finally {
      switchingDemo.current = false;
      if (request === dashboardRequest.current) setLoadingDashboard(false);
    }
  };

  const authenticate = async (credentials: Credentials, ownerName?: string) => {
    const session = ownerName
      ? await api.register({ ...credentials, owner_name: ownerName })
      : await api.login(credentials);
    ++dashboardRequest.current;
    setDemoShopId(null);
    setDashboard(null);
    setError(false);
    setAccount(session);
    await AsyncStorage.multiRemove([STORAGE_DEMO_KEY, 'kadaios.onboarding_completed']).catch(() => {});
    if (session.profile && session.preferences) void loadDashboard(session.profile.id, false);
    return session;
  };

  const saveProfile = async (payload: CreateShopPayload) => {
    await languageSync.current;
    const profile = account?.profile ? await api.editShop(payload) : await api.createShop(payload);
    setAccount((current) => current ? {
      ...current, profile,
      preferences: current.preferences && { ...current.preferences, preferred_language: profile.preferred_language },
    } : current);
    setDashboard((current) => current?.shop.id === profile.id ? { ...current, shop: profile } : current);
    await AsyncStorage.setItem(STORAGE_LANG_KEY, profile.preferred_language).catch(() => {});
    await applyLanguage(profile.preferred_language);
    return profile;
  };

  const savePreferences = async (payload: BusinessPreferences) => {
    await languageSync.current;
    const preferences = await api.saveBusinessPreferences(payload);
    const profile = account?.profile;
    if (!profile) return;
    setAccount((current) => current ? {
      ...current,
      profile: { ...profile, preferred_language: preferences.preferred_language },
      preferences,
    } : current);
    await AsyncStorage.setItem(STORAGE_LANG_KEY, preferences.preferred_language).catch(() => {});
    await applyLanguage(preferences.preferred_language);
    void loadDashboard(profile.id, false);
  };

  const logout = async () => {
    await languageSync.current;
    await api.logout();
    ++dashboardRequest.current;
    setAccount(null);
    setDemoShopId(null);
    setDashboard(null);
    setError(false);
    setLoadingDashboard(false);
    await AsyncStorage.multiRemove([STORAGE_DEMO_KEY, 'kadaios.active_shop_id', 'kadaios.onboarding_completed']).catch(() => {});
  };

  const exitDemo = async () => {
    if (account) return;
    if (switchingDemo.current) throw new ApiError(409, 'shop_switch_pending');
    await AsyncStorage.multiRemove([STORAGE_DEMO_KEY, 'kadaios.active_shop_id', 'kadaios.onboarding_completed']);
    ++dashboardRequest.current;
    setDemoShopId(null);
    setDashboard(null);
    setError(false);
    setLoadingDashboard(false);
  };

  return (
    <AppContext.Provider value={{
      initializing, loadingDashboard, error, health, checkingHealth, publicDemo, demoShops, preferredLanguage, dashboard, account, demoShopId,
      activeShop, canEnterWorkspace, refreshHealth, refreshDashboard, selectLanguage, enterDemoShop, authenticate,
      saveProfile, savePreferences, logout, exitDemo,
    }}>
      {children}
    </AppContext.Provider>
  );
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
