import { StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';

import { getLanguageOption } from '@/constants/languages';
import { useCopy, type CopyKey } from '@/locales';
import type { IconName } from '@/theme/features';
import { Colors, Radius, Spacing } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { DashboardAlert, DashboardEvent, DashboardProduct, LanguageCode } from '@/types/api';

import { EmptyState } from './ui/feedback';
import { Icon, ui } from './ui/shared';

const unitKeys: Partial<Record<string, CopyKey>> = {
  kg: 'unit.kg', g: 'unit.g', l: 'unit.l', ml: 'unit.ml', pcs: 'unit.pcs', pack: 'unit.pack',
  pouch: 'unit.pouch', bottle: 'unit.bottle', bag: 'unit.bag', loaf: 'unit.loaf',
  jar: 'unit.jar', tray: 'unit.tray', block: 'unit.block', cup: 'unit.cup', box: 'ops.box',
};

export function dashboardCurrency(language: LanguageCode) {
  return new Intl.NumberFormat(getLanguageOption(language).locale, {
    style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 2,
  });
}

function useRecordFormat(language: LanguageCode) {
  const t = useCopy(language);
  const number = new Intl.NumberFormat(getLanguageOption(language).locale, { maximumFractionDigits: 3 });
  const quantity = (product: DashboardProduct, milli: number) => {
    const unit = Object.hasOwn(unitKeys, product.unit) ? unitKeys[product.unit] : undefined;
    return `${number.format(milli / 1000)} ${unit ? t(unit) : product.unit}`;
  };
  const name = (product: DashboardProduct) => product.localized_names[language] ?? product.name;
  return { t, quantity, name, number };
}

const alertAppearance = {
  out_of_stock: { icon: 'cube-outline', title: 'attention.out', tone: 'error' },
  low_stock: { icon: 'warning-outline', title: 'attention.low', tone: 'warning' },
  expired: { icon: 'alert-circle-outline', title: 'attention.expired', tone: 'error' },
  near_expiry: { icon: 'calendar-outline', title: 'attention.near', tone: 'warning' },
} as const satisfies Record<DashboardAlert['kind'], { icon: IconName; title: CopyKey; tone: 'error' | 'warning' }>;

export function DashboardAlerts({ alerts, language }: { alerts: DashboardAlert[]; language: LanguageCode }) {
  const { t, quantity, name, number } = useRecordFormat(language);
  if (!alerts.length) return <EmptyState title={t('attention.clear')} message={t('attention.clearNote')} />;

  return (
    <View style={styles.list}>
      {alerts.map(({ kind, product, quantity_milli, days_until_expiry }) => {
        const { icon, title, tone } = alertAppearance[kind];
        const color = Colors[tone];
        const days = days_until_expiry ?? 0;
        const details = kind === 'near_expiry'
          ? t(days === 0 ? 'attention.today' : days === 1 ? 'attention.tomorrow' : 'attention.inDays', { days: number.format(days) })
          : kind === 'out_of_stock' ? undefined : t(
            kind === 'expired' ? 'attention.expiredQty' : 'attention.remaining',
            { quantity: quantity(product, quantity_milli ?? 0) },
          );
        return (
          <View key={`${kind}-${product.id}`} style={[ui.card, styles.row]}>
            <View style={[styles.symbol, { backgroundColor: color.surface }]}><Icon name={icon} color={color.text} /></View>
            <View style={ui.copy}>
              <Text style={[Typography.button, ui.ink]}>{name(product)}</Text>
              <Text style={[Typography.caption, { color: color.text }]}>{t(title)}</Text>
              {details && <Text style={[Typography.body, ui.muted]}>{details}</Text>}
            </View>
          </View>
        );
      })}
    </View>
  );
}

const eventAppearance = {
  sale: { icon: 'receipt-outline', title: 'activity.sale', tone: 'success' },
  expense: { icon: 'wallet-outline', title: 'activity.expense', tone: 'error' },
  income: { icon: 'cash-outline', title: 'ops.income', tone: 'success' },
  stock_in: { icon: 'add-circle-outline', title: 'activity.stockIn', tone: 'info' },
  stock_out: { icon: 'remove-circle-outline', title: 'activity.stockOut', tone: 'warning' },
} as const satisfies Record<DashboardEvent['kind'], { icon: IconName; title: CopyKey; tone: keyof Pick<typeof Colors, 'success' | 'error' | 'info' | 'warning'> }>;

const movementTitles = {
  opening: 'activity.opening', purchase: 'activity.receipt', sale: 'activity.sold', adjustment: 'activity.adjustment',
} as const;

export function DashboardActivity({ events, language, demo }: {
  events: DashboardEvent[];
  language: LanguageCode;
  demo: boolean;
}) {
  const { t, quantity, name } = useRecordFormat(language);
  const formatMoney = dashboardCurrency(language);
  const moment = new Intl.DateTimeFormat(getLanguageOption(language).locale, {
    dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata',
  });
  if (!events.length) return <EmptyState title={t('dashboard.noActivity')} message={t('activity.emptyNote')} />;

  return (
    <View style={styles.list}>
      {events.map((event) => {
        const { icon, title, tone } = eventAppearance[event.kind];
        const color = Colors[tone];
        let description = event.title;
        if (event.product && event.movement) {
          description = `${name(event.product)} · ${t(movementTitles[event.movement])}`;
        } else if (demo && description === 'Simulated counter sale') {
          description = t('activity.demoSale');
        } else if (demo && description === 'Simulated delivery expense') {
          description = t('activity.demoExpense');
        }
        const value = event.amount_paise !== null
          ? formatMoney.format(event.amount_paise / 100)
          : event.product && event.quantity_milli !== null
            ? `${event.kind === 'stock_out' ? '−' : '+'}${quantity(event.product, event.quantity_milli)}`
            : undefined;
        return (
          <View key={`${event.kind}-${event.id}`} style={[ui.card, styles.row]}>
            <View style={[styles.symbol, { backgroundColor: color.surface }]}><Icon name={icon} color={color.text} /></View>
            <View style={ui.copy}>
              <View style={styles.eventHeading}>
                <Text style={[Typography.button, { color: color.text }]}>{t(title)}</Text>
                {value && <Text style={[Typography.button, ui.ink]}>{value}</Text>}
              </View>
              {description && <Text style={[Typography.body, ui.ink]}>{description}</Text>}
              <Text style={[Typography.caption, ui.muted]}>{moment.format(new Date(event.occurred_at))}</Text>
            </View>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: Spacing.xs },
  row: { flexDirection: 'row', alignItems: 'flex-start', gap: Spacing.sm, padding: Spacing.sm },
  symbol: { width: 38, height: 38, borderRadius: Radius.sm, alignItems: 'center', justifyContent: 'center' },
  eventHeading: { flexDirection: 'row', justifyContent: 'space-between', flexWrap: 'wrap', gap: Spacing.xs },
});
