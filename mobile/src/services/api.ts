import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import type { ShopScope } from '@/types/operations';

import {
  Account,
  BusinessPreferences,
  CreateShopPayload,
  Credentials,
  DashboardData,
  HealthStatus,
  InventoryBatch,
  InventoryItem,
  Preferences,
  PreferencesUpdatePayload,
  Product,
  Shop,
} from '@/types/api';

function resolveApiBaseUrl(): string {
  if (Platform.OS === 'web' && process.env.EXPO_PUBLIC_SAME_ORIGIN === 'true') {
    return '';
  }

  const configured = process.env.EXPO_PUBLIC_API_URL?.trim();
  if (configured) {
    return configured.replace(/\/+$/, '');
  }

  if (Platform.OS === 'web') {
    return 'http://localhost:8000';
  }

  // Android emulator maps host loopback to 10.0.2.2; iOS simulator uses localhost.
  if (Platform.OS === 'android') {
    return 'http://10.0.2.2:8000';
  }

  return 'http://localhost:8000';
}

export const API_BASE_URL = resolveApiBaseUrl();

const SESSION_KEY = 'kadaios.session';
const native = Platform.OS !== 'web';
const REQUEST_TIMEOUT_MS = 5000;
const RETRYABLE_STATUSES = new Set([0, 408, 502, 503, 504]);

export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string) {
    super(code);
  }

  get isConnectionError(): boolean {
    return RETRYABLE_STATUSES.has(this.status);
  }
}

async function readResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = 'request_failed';
    try {
      const errorBody = await response.json();
      if (typeof errorBody?.detail === 'string') {
        detail = errorBody.detail;
      }
    } catch {
      // Ignore non-JSON error body
    }
    throw new ApiError(response.status, detail);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

async function fetchJson<T>(url: string, options: RequestInit): Promise<T> {
  const callerSignal = options.signal;
  const controller = new AbortController();
  const cancel = () => controller.abort();
  if (callerSignal?.aborted) cancel();
  const timeout = setTimeout(cancel, REQUEST_TIMEOUT_MS);
  callerSignal?.addEventListener('abort', cancel, { once: true });
  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    return await readResponse<T>(response);
  } catch (cause) {
    if (callerSignal?.aborted) throw cause;
    if (controller.signal.aborted) throw new ApiError(0, 'request_timeout');
    if (cause instanceof ApiError) throw cause;
    if (cause instanceof SyntaxError) throw new ApiError(500, 'invalid_response');
    throw new ApiError(0, 'connection_failed');
  } finally {
    clearTimeout(timeout);
    callerSignal?.removeEventListener('abort', cancel);
  }
}

async function requestJson<T>(path: string, init?: RequestInit, demo = false): Promise<T> {
  const url = `${API_BASE_URL}${path}`;
  const token = native && !demo ? await SecureStore.getItemAsync(SESSION_KEY) : null;
  const options: RequestInit = {
    ...init,
    credentials: demo || native ? 'omit' : 'include',
    headers: {
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init?.headers ?? {}),
    },
  };
  try {
    return await fetchJson<T>(url, options);
  } catch (cause) {
    const safeRead = (options.method ?? 'GET') === 'GET';
    if (!safeRead || options.signal?.aborted ||
        !(cause instanceof ApiError) || !cause.isConnectionError) {
      throw cause;
    }
    return fetchJson<T>(url, options);
  }
}

type SessionResponse = Omit<Account, 'profile' | 'preferences'> & Partial<Pick<Account, 'profile' | 'preferences'>> & {
  session_token?: string;
};

async function authenticate(path: 'register' | 'login', payload: Credentials & { owner_name?: string }): Promise<Account> {
  const { user, profile, preferences, session_token } = await requestJson<SessionResponse>(`/api/auth/${path}`, {
    method: 'POST',
    headers: native ? { 'X-KadaiOS-Client': 'native' } : undefined,
    body: JSON.stringify(payload),
  });
  if (native) {
    if (!session_token) throw new ApiError(401, 'session_required');
    try {
      await SecureStore.setItemAsync(SESSION_KEY, session_token);
    } catch (error) {
      await requestJson('/api/auth/logout', {
        method: 'POST',
        headers: { Authorization: `Bearer ${session_token}` },
      }).catch(() => {});
      throw error;
    }
  }
  return { user, profile: profile ?? null, preferences: preferences ?? null };
}

export const api = {
  getHealth: (signal?: AbortSignal) => requestJson<HealthStatus>('/health', { signal }, true),
  listShops: () => requestJson<Shop[]>('/api/shops', undefined, true),
  me: (signal?: AbortSignal) => requestJson<Account>('/api/auth/me', { signal }),
  register: (payload: Credentials & { owner_name: string }) => authenticate('register', payload),
  login: (payload: Credentials) => authenticate('login', payload),
  clearNativeSession: () => native ? SecureStore.deleteItemAsync(SESSION_KEY) : Promise.resolve(),
  logout: async () => {
    await requestJson<void>('/api/auth/logout', { method: 'POST' });
    await api.clearNativeSession().catch(() => {});
  },
  createShop: (payload: CreateShopPayload) =>
    requestJson<Shop>('/api/business/profile', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  editShop: (payload: CreateShopPayload) =>
    requestJson<Shop>('/api/business/profile', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  saveBusinessPreferences: (payload: BusinessPreferences) =>
    requestJson<BusinessPreferences>('/api/business/preferences', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  saveBusinessLanguage: (language: BusinessPreferences['preferred_language']) =>
    requestJson<void>('/api/business/preferences', {
      method: 'PATCH',
      body: JSON.stringify({ preferred_language: language }),
    }),
  getDashboard: (shopId?: number | null, demo = false) =>
    requestJson<DashboardData>(
      shopId ? `/api/dashboard/summary?shop_id=${shopId}` : '/api/dashboard/summary', undefined, demo,
    ),
  getProducts: (shopId?: number | null) =>
    requestJson<Product[]>(
      shopId ? `/api/shops/${shopId}/products` : '/api/products'
    ),
  getInventory: (shopId?: number, demo = false) =>
    requestJson<InventoryItem[]>(
      shopId === undefined ? '/api/inventory' : `/api/inventory?shop_id=${shopId}`, undefined, demo,
    ),
  getInventoryBatches: (shopId?: number, productId?: number, demo = false) => {
    const params = new URLSearchParams();
    if (shopId !== undefined) params.set('shop_id', String(shopId));
    if (productId !== undefined) params.set('product_id', String(productId));
    return requestJson<InventoryBatch[]>(`/api/inventory/batches?${params}`, undefined, demo);
  },
  getPreferences: () => requestJson<Preferences>('/api/preferences', undefined, true),
  updatePreferences: (payload: PreferencesUpdatePayload) =>
    requestJson<Preferences>('/api/preferences', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }, true),
};

const demoSessions = new Map<number, Promise<{ token: string }>>();

function getDemoSession(id: number) {
  const existing = demoSessions.get(id);
  if (existing) return existing;
  const current = requestJson<{ token: string }>('/api/demo/session', {
    method: 'POST', body: JSON.stringify({ shop_id: id }),
  }, true).catch((error) => {
    demoSessions.delete(id);
    throw error;
  });
  demoSessions.set(id, current);
  return current;
}

export function businessRead<T>(shop: ShopScope, path: string, filters: Record<string, string> = {}, signal?: AbortSignal) {
  const params = new URLSearchParams({ shop_id: String(shop.id), ...filters });
  if (path.startsWith('intelligence/')) return scopedRequest<T>(shop, `/api/${path}?${params}`, { signal });
  return requestJson<T>(`/api/${path}?${params}`, { signal }, shop.is_demo);
}

async function scopedRequest<T>(shop: ShopScope, url: string, init: RequestInit): Promise<T> {
  const send = async () => {
    const headers = shop.is_demo ? { 'X-KadaiOS-Demo-Session': (await getDemoSession(shop.id)).token } : undefined;
    return requestJson<T>(url, { ...init, headers }, shop.is_demo);
  };
  try {
    return await send();
  } catch (error) {
    if (!shop.is_demo || !(error instanceof ApiError) || error.code !== 'DEMO_SESSION_REQUIRED') throw error;
    demoSessions.delete(shop.id);
    return send();
  }
}

export function businessWrite<T>(shop: ShopScope, path: string, body?: object, method = 'POST'): Promise<T> {
  return scopedRequest<T>(shop, `/api/${path}?shop_id=${shop.id}`, { method, body: JSON.stringify(body) });
}
