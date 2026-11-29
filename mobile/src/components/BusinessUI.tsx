import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useRef, useState, type ReactNode } from 'react';
import { Platform, Pressable, RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { dashboardCurrency } from '@/components/DashboardRecords';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { AlertCard, EmptyState, LoadingState } from '@/components/ui/feedback';
import { SelectInput } from '@/components/ui/fields';
import { ScreenHeader } from '@/components/ui/navigation';
import { Icon, ui } from '@/components/ui/shared';
import { Text } from '@/components/ui/text';
import { getLanguageOption } from '@/constants/languages';
import { useApp } from '@/context/AppContext';
import { useCopy, type CopyKey } from '@/locales';
import { ApiError, businessRead, businessWrite } from '@/services/api';
import type { IconName } from '@/theme/features';
import { Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { LanguageCode } from '@/types/api';
import type { ShopScope } from '@/types/operations';

export const categoryKeys = {
  grocery: 'ops.grocery', dairy: 'ops.dairy', vegetables: 'ops.vegetables', fruits: 'ops.fruits',
  snacks: 'ops.snacks', beverages: 'ops.beverages', household: 'ops.household', personal_care: 'ops.personal_care', other: 'ops.other',
} satisfies Record<string, CopyKey>;
export const unitKeys = {
  pack: 'unit.pack', pcs: 'unit.pcs', kg: 'unit.kg', g: 'unit.g', l: 'unit.l', ml: 'unit.ml', box: 'ops.box',
  pouch: 'unit.pouch', bottle: 'unit.bottle', bag: 'unit.bag', loaf: 'unit.loaf',
  jar: 'unit.jar', tray: 'unit.tray', block: 'unit.block', cup: 'unit.cup',
} satisfies Record<string, CopyKey>;
export const stockUnitKeys = { pack: 'unit.pack', pcs: 'unit.pcs', kg: 'unit.kg', g: 'unit.g', l: 'unit.l', ml: 'unit.ml', box: 'ops.box' } as const;
export const payKeys = { cash: 'ops.cash', upi: 'ops.upi', credit: 'ops.credit' } as const;
export const periodKeys = { all: 'ops.allTime', today: 'ops.today', week: 'ops.week' } as const;
export const transactionKeys = { all: 'ops.all', sale: 'activity.sale', income: 'ops.income', expense: 'activity.expense', inventory: 'ops.inventory' } as const;
export const reasonKeys = { damage: 'ops.damage', expired: 'attention.expired', missing: 'ops.missing', recount: 'ops.recount', other: 'ops.other' } as const;
export const movementKeys = { opening: 'activity.opening', purchase: 'activity.receipt', sale: 'activity.sold', adjustment: 'activity.adjustment' } as const;
export const expenseKeys = {
  electricity: 'ops.electricity', rent: 'ops.rent', transport: 'ops.transport', wholesale: 'ops.wholesale',
  wages: 'ops.wages', packaging: 'ops.packaging', maintenance: 'ops.maintenance', other: 'ops.other',
} as const;
const errors: Record<string, CopyKey> = {
  PRODUCT_NOT_FOUND: 'ops.errProduct', AMBIGUOUS_PRODUCT: 'ops.errDuplicate', INVALID_QUANTITY: 'ops.errQty',
  INVALID_PRICE: 'ops.errPrice', INVALID_AMOUNT: 'ops.errAmount', INVALID_DATE: 'ops.errDate',
  INSUFFICIENT_STOCK: 'ops.errStock', EXPIRED_STOCK: 'ops.errExpired', PRODUCT_ARCHIVED: 'ops.errArchived',
  PRICE_CHANGED: 'ops.errChanged', UNAUTHORIZED: 'ops.errAuth', session_required: 'ops.errAuth',
  DEMO_SESSION_REQUIRED: 'ops.errAuth', DUPLICATE_OPERATION: 'ops.errOperation', INVALID_INPUT: 'ops.errInput',
  ARCHIVE_HAS_STOCK: 'ops.errArchiveStock', BARCODE_IN_USE: 'ops.errBarcode', BILL_NOT_FOUND: 'ops.errBill',
  TRANSACTION_FAILED: 'ops.errFailed',
};

export function operationError(error: unknown): CopyKey {
  if (error instanceof ApiError) {
    if (Object.hasOwn(errors, error.code)) return errors[error.code];
    if (error.isConnectionError) return 'ops.errConnection';
  }
  return 'ops.errFailed';
}

export function categoryValue(category: string) {
  const aliases: Record<string, keyof typeof categoryKeys> = {
    groceries: 'grocery', grains: 'grocery', pulses: 'grocery', bakery: 'snacks', produce: 'vegetables',
  };
  const key = category.toLowerCase();
  return Object.hasOwn(categoryKeys, key) ? key as keyof typeof categoryKeys
    : Object.hasOwn(aliases, key) ? aliases[key] : 'other';
}

export function lookup(keys: Record<string, CopyKey>, value: string): CopyKey | undefined {
  return Object.hasOwn(keys, value) ? keys[value] : undefined;
}

export function useBusinessFormat(override?: LanguageCode) {
  const { preferredLanguage } = useApp();
  const language = override ?? preferredLanguage;
  const t = useCopy(language);
  const locale = getLanguageOption(language).locale;
  const currency = dashboardCurrency(language);
  const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 3 });
  const date = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeZone: 'Asia/Kolkata' });
  const time = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' });
  return {
    t, number: (value: number) => number.format(value), money: (paise: number) => currency.format(paise / 100),
    unit: (unit: string) => { const key = lookup(unitKeys, unit); return key ? t(key) : unit; },
    date: (value: string) => date.format(new Date(`${value}T00:00:00Z`)),
    time: (value: string) => time.format(new Date(value)),
    name: (item: { name: string; localized_names: Partial<Record<typeof language, string>> }) => item.localized_names[language] ?? item.name,
  };
}

export function businessDate() {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(new Date());
  return ['year', 'month', 'day'].map((kind) => parts.find((part) => part.type === kind)?.value).join('-');
}

export function dateValid(value: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value < '0001-01-01') return false;
  const time = Date.parse(`${value}T00:00:00Z`);
  return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === value;
}

export function scaledValue(input: string, digits: number) {
  const value = input.trim().replace(',', '.');
  if (!new RegExp(`^\\d+(?:\\.\\d{1,${digits}})?$`).test(value)) return null;
  const [whole, fraction = ''] = value.split('.');
  const result = Number(whole) * 10 ** digits + Number(fraction.padEnd(digits, '0'));
  return Number.isSafeInteger(result) && result <= 1_000_000_000 ? result : null;
}

export function discreteUnit(unit: string) {
  return !['kg', 'g', 'l', 'ml'].includes(unit);
}

export function useBusinessRead<T>(shop: ShopScope, path: string, filters: Record<string, string> = {}) {
  const filterKey = JSON.stringify(filters);
  const [snapshot, setSnapshot] = useState<{ key: string; result: T }>();
  const [fault, setFault] = useState<{ key: string; error: CopyKey }>();
  const [revision, setRevision] = useState(0);
  const key = `${shop.id}/${path}/${filterKey}/${revision}`;

  useFocusEffect(useCallback(() => {
    const controller = new AbortController();
    businessRead<T>(shop, path, JSON.parse(filterKey), controller.signal).then(
      (result) => { if (!controller.signal.aborted) { setFault(undefined); setSnapshot({ key, result }); } },
      (error) => { if (!controller.signal.aborted) setFault({ key, error: operationError(error) }); },
    );
    return () => controller.abort();
  }, [shop, path, filterKey, key]));

  return {
    result: snapshot?.key === key ? snapshot.result : undefined,
    error: fault?.key === key ? fault.error : undefined,
    retry: () => setRevision((value) => value + 1),
  };
}

export function useBusinessMutation(shop: ShopScope) {
  const { refreshDashboard } = useApp();
  const pending = useRef<{ signature: string; id: string } | undefined>(undefined);
  const locked = useRef(false);
  const [busy, setBusy] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const [error, setError] = useState<CopyKey>();
  const submit = async <T,>(path: string, body: object, onSuccess: (data: T) => void, method = 'POST', onError?: (error: unknown) => void) => {
    if (locked.current) return;
    const signature = JSON.stringify([path, body, method]);
    if (pending.current && pending.current.signature !== signature) return;
    pending.current ??= { signature, id: `op-${Date.now()}-${Math.random().toString(36).slice(2)}` };
    locked.current = true;
    setBusy(true);
    setError(undefined);
    try {
      const data = await businessWrite<T>(shop, path, { ...body, operation_id: pending.current.id }, method);
      pending.current = undefined;
      setUncertain(false);
      void refreshDashboard();
      onSuccess(data);
    } catch (cause) {
      const retrySame = cause instanceof ApiError && cause.status !== 401 &&
        (cause.isConnectionError || cause.status >= 500);
      if (!retrySame) pending.current = undefined;
      setUncertain(retrySame);
      setError(operationError(cause));
      onError?.(cause);
    } finally {
      locked.current = false;
      setBusy(false);
    }
  };
  return { busy, uncertain, error, submit, busyOrUncertain: busy || uncertain };
}

export function BusinessPage({ title, children, back, onRefresh, refreshing }: {
  title: string; children: ReactNode; back?: boolean; onRefresh?: () => void; refreshing?: boolean;
}) {
  const t = useCopy();
  const router = useRouter();
  return (
    <SafeAreaView style={styles.page} edges={back ? ['top', 'left', 'right', 'bottom'] : ['top', 'left', 'right']}>
      <ScrollView style={styles.page} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled"
        refreshControl={onRefresh && Platform.OS !== 'web'
          ? <RefreshControl refreshing={!!refreshing} onRefresh={onRefresh} tintColor={Colors.primary} colors={[Colors.primary]} />
          : undefined}>
        <View style={styles.header}>
          <View style={ui.copy}>
            <ScreenHeader title={title} backLabel={t('common.back')} onBack={back ? () => {
              if (router.canGoBack()) router.back(); else router.replace('/');
            } : undefined} />
          </View>
          {onRefresh && <SecondaryButton label={t('common.refresh')} onPress={onRefresh} />}
        </View>
        {children}
      </ScrollView>
    </SafeAreaView>
  );
}

export function BusinessCard({ children, tone }: { children: ReactNode; tone?: 'info' | 'success' | 'warning' | 'error' }) {
  return <View style={[ui.card, styles.card, tone ? { backgroundColor: Colors[tone].surface } : undefined]}>{children}</View>;
}

export function BusinessHeading({ children }: { children: ReactNode }) {
  return <Text role="heading" style={[Typography.card, ui.ink]}>{children}</Text>;
}

export function BusinessLine({ label, value }: { label: string; value: string }) {
  return <View style={styles.line}><Text style={[Typography.body, ui.ink]}>{label}</Text><Text style={[Typography.button, ui.ink]}>{value}</Text></View>;
}

export function BusinessRow({ icon, title, detail, value, tone = 'info', onPress }: {
  icon: IconName; title: string; detail?: string; value?: string;
  tone?: 'info' | 'success' | 'warning' | 'error'; onPress?: () => void;
}) {
  const content = <>
    <View style={[styles.symbol, { backgroundColor: Colors[tone].surface }]}><Icon name={icon} color={Colors[tone].text} /></View>
    <View style={ui.copy}>
      <BusinessHeading>{title}</BusinessHeading>
      {detail ? <Text style={[Typography.body, ui.muted]}>{detail}</Text> : null}
      {value ? <Text style={[Typography.button, ui.ink]}>{value}</Text> : null}
    </View>
    {onPress && <Icon name="chevron-forward" />}
  </>;
  return onPress
    ? <Pressable accessibilityRole="button" onPress={onPress} style={({ pressed }) => [ui.card, styles.row, pressed && ui.pressed]}>{content}</Pressable>
    : <View style={[ui.card, styles.row]}>{content}</View>;
}

export function BusinessSelect<T extends string>({ label, keys, value, onChange, disabled }: {
  label: string; keys: Record<T, CopyKey>; value: T; onChange: (value: T) => void; disabled?: boolean;
}) {
  const t = useCopy();
  const options = (Object.keys(keys) as T[]).map((key) => ({ value: key, label: t(keys[key]) }));
  return <SelectInput label={label} options={options} value={value} onChange={(next) => onChange(next as T)}
    disabled={disabled} closeLabel={t('ops.cancel')} />;
}

export function BusinessFeedback({ error, retry, empty }: { error?: CopyKey; retry?: () => void; empty?: boolean }) {
  const t = useCopy();
  if (error) return <AlertCard title={t(error)} tone="error" announce
    action={retry ? { label: t('common.refresh'), onPress: retry } : undefined} />;
  if (empty) return <EmptyState title={t('ops.empty')} />;
  return <LoadingState label={t('common.loading')} />;
}

export function ConfirmActions({ busy, uncertain, onConfirm, onCancel, label, cancelLabel }: {
  busy: boolean; uncertain?: boolean; onConfirm: () => void; onCancel: () => void; label: string; cancelLabel?: string;
}) {
  const t = useCopy();
  return <>
    <PrimaryButton label={uncertain ? t('ops.retrySave') : label} icon="checkmark-outline" loading={busy} onPress={onConfirm} />
    <SecondaryButton label={cancelLabel ?? t('ops.cancel')} disabled={busy || uncertain} onPress={onCancel} />
  </>;
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.sm },
  header: { flexDirection: 'row', alignItems: 'flex-start', gap: Spacing.xs, flexWrap: 'wrap' },
  card: { gap: Spacing.sm },
  line: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', gap: Spacing.xs },
  row: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm, minHeight: Touch.min },
  symbol: { width: 38, height: 38, alignItems: 'center', justifyContent: 'center', borderRadius: Radius.sm },
});
