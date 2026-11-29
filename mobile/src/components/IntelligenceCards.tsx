import { useRouter } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, categoryKeys, categoryValue, expenseKeys, lookup, useBusinessFormat } from '@/components/BusinessUI';
import { SecondaryButton } from '@/components/ui/buttons';
import { Text } from '@/components/ui/text';
import { ui } from '@/components/ui/shared';
import { Spacing, Colors } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { LanguageCode } from '@/types/api';
import type { BusinessIntelligence, ExpiryBatch, ExpirySummary, Forecast, IntelligenceCard, IntelligenceOverview, Recommendation, RestockPreferences } from '@/types/intelligence';

export const stockRiskKeys = {
  critical: 'intel.riskCritical', restock_soon: 'intel.riskRestock', monitor: 'intel.riskMonitor',
  insufficient_data: 'intel.riskInsufficient', healthy: 'intel.riskHealthy',
} as const;

export const expiryKeys = {
  expired: 'attention.expired', today: 'intel.expiresToday', tomorrow: 'intel.expiresTomorrow',
  three_days: 'intel.expiresThree', seven_days: 'intel.expiresSeven', clear: 'intel.expiryClear', unknown: 'intel.expiryUnknown',
} as const;

const trendKeys = {
  up: 'intel.trendUp', down: 'intel.trendDown', flat: 'intel.trendFlat',
  no_baseline: 'intel.noBaseline', insufficient_data: 'intel.shortHistory',
} as const;

const warningKeys = {
  near_expiry: 'intel.warnExpiry', unknown_shelf_life: 'intel.warnShelfLife', availability_gap: 'intel.warnSupply',
  changing_sales: 'intel.warnChangingSales',
} as const;

const useQuantity = (language?: LanguageCode) => {
  const format = useBusinessFormat(language);
  return { ...format, quantity: (milli: number, unit: string) => format.number(milli / 1000) + ' ' + format.unit(unit) };
};

export function ForecastCard({ row, assumptions, language }: { row: Forecast; assumptions: RestockPreferences; language?: LanguageCode }) {
  const f = useQuantity(language);
  const router = useRouter();
  const id = String(row.product_id);
  const status = !row.available_milli ? 'attention.out' : stockRiskKeys[row.risk];
  return <BusinessCard tone={row.risk === 'critical' ? 'error' : row.risk === 'restock_soon' ? 'warning' : 'info'}>
    <BusinessHeading>{f.name(row)}</BusinessHeading>
    <BusinessLine label={f.t('ops.status')} value={f.t(status)} />
    <BusinessLine label={f.t('ops.available')} value={f.quantity(row.available_milli, row.unit)} />
    <BusinessLine label={f.t('intel.dailySales')} value={row.average_daily_milli === null ? f.t('intel.shortHistory') : f.quantity(row.average_daily_milli, row.unit)} />
    <BusinessLine label={f.t('intel.daysLeft')} value={row.days_remaining === null ? f.t('intel.unavailable') : f.t('intel.days', { countValue: f.number(row.days_remaining) })} />
    <BusinessLine label={f.t('intel.delivery')} value={f.t('intel.days', { countValue: f.number(assumptions.supplier_days) })} />
    {row.reorder_point_milli !== null && <BusinessLine label={f.t('intel.reorderPoint')} value={f.quantity(row.reorder_point_milli, row.unit)} />}
    {row.recommended_milli !== null && <BusinessLine label={f.t('intel.buyQuantity')} value={f.quantity(row.recommended_milli, row.unit)} />}
    <Text style={[Typography.body, ui.muted]}>{f.t('intel.observation', { days: f.number(row.observed_days) })}</Text>
    {row.warnings.map((warning) => <Text key={warning} style={[Typography.body, ui.muted]}>{f.t(warningKeys[warning])}</Text>)}
    {row.recommended_milli !== null && row.recommended_milli > 0 &&
      <Text style={[Typography.body, ui.muted]}>{f.t('intel.reviewPurchase')}</Text>}
    <SecondaryButton label={f.t('ops.product')} onPress={() => router.push({ pathname: '/product', params: { id } })} />
    <SecondaryButton label={f.t('ops.addStock')} onPress={() => router.push({ pathname: '/stock-change', params: { id, mode: 'add' } })} />
    <SecondaryButton label={f.t('intel.salesHistory')} onPress={() => router.push({ pathname: '/transactions', params: { product: id } })} />
  </BusinessCard>;
}

export function ExpiryOverview({ summary, language }: { summary: ExpirySummary; language?: LanguageCode }) {
  const f = useBusinessFormat(language);
  return <>
    <BusinessLine label={f.t('intel.nearBatches')} value={f.number(summary.near_expiry_count)} />
    <BusinessLine label={f.t('intel.expiredBatches')} value={f.number(summary.expired_count)} />
    <BusinessLine label={f.t('intel.costRisk')} value={f.money(summary.cost_paise)} />
    {summary.unknown_cost_count > 0 && <Text style={[Typography.body, ui.muted]}>{f.t('intel.unknownCosts', { countValue: f.number(summary.unknown_cost_count) })}</Text>}
  </>;
}

export function ExpiryCard({ batch, language }: { batch: ExpiryBatch; language?: LanguageCode }) {
  const f = useQuantity(language);
  const router = useRouter();
  const id = String(batch.product_id);
  return <BusinessCard tone={batch.state === 'expired' ? 'error' : batch.action ? 'warning' : undefined}>
    <BusinessHeading>{f.name(batch)}</BusinessHeading>
    <BusinessLine label={f.t('ops.status')} value={f.t(expiryKeys[batch.state])} />
    <BusinessLine label={f.t('ops.quantity')} value={f.quantity(batch.quantity_milli, batch.unit)} />
    <BusinessLine label={f.t('ops.expiry')} value={batch.expiry_date ? f.date(batch.expiry_date) : f.t('ops.noExpiry')} />
    {batch.days_until_expiry !== null && batch.days_until_expiry >= 0 &&
      <BusinessLine label={f.t('intel.daysUntilExpiry')} value={f.number(batch.days_until_expiry)} />}
    <BusinessLine label={f.t(batch.action ? 'intel.costRisk' : 'ops.buyPrice')}
      value={batch.cost_paise === null ? f.t('intel.costUnknown') : f.money(batch.cost_paise)} />
    {batch.potential_retail_paise !== null && batch.action &&
      <BusinessLine label={f.t('intel.retailValue')} value={f.money(batch.potential_retail_paise)} />}
    {batch.estimated_unsold_milli !== null && batch.state !== 'expired' &&
      <BusinessLine label={f.t('intel.unsold')} value={f.quantity(batch.estimated_unsold_milli, batch.unit)} />}
    {batch.action && <Text style={[Typography.body, ui.muted]}>{f.t(batch.action === 'remove_expired' ? 'intel.removeExpired' : 'intel.sellEarliest')}</Text>}
    <SecondaryButton label={f.t('ops.product')} onPress={() => router.push({ pathname: '/product', params: { id } })} />
    <SecondaryButton label={f.t('intel.batchDetails')} onPress={() => router.push({ pathname: '/product', params: { id, batch: String(batch.batch_id) } })} />
    <SecondaryButton label={f.t('ops.adjustStock')} onPress={() => router.push({ pathname: '/stock-change', params: { id, mode: 'adjust', reason: batch.state === 'expired' ? 'expired' : undefined } })} />
  </BusinessCard>;
}

export function TipCard({ tip, language, footer }: { tip: Recommendation; language?: LanguageCode; footer?: React.ReactNode }) {
  const f = useQuantity(language);
  const router = useRouter();
  const evidence = tip.evidence;
  const productName = evidence.localized_names ? f.name({ name: evidence.name ?? '', localized_names: evidence.localized_names }) : evidence.name;
  const category = evidence.category && lookup(expenseKeys, evidence.category.toLowerCase());
  const destination = tip.action === 'review_money' ? '/money' : tip.action === 'review_sales' ? '/transactions'
    : evidence.batch_id ? '/rescue' : '/stock-warnings';
  const actionKey = tip.action === 'review_money' ? 'tool.money' : tip.action === 'review_sales' ? 'intel.salesHistory'
    : evidence.batch_id ? 'feature.saveProducts' : 'feature.stockWarnings';
  return <BusinessCard tone={tip.priority <= 2 ? 'error' : tip.priority <= 4 ? 'warning' : 'info'}>
    <BusinessHeading>{f.t(`intel.tip.${tip.category}`)}</BusinessHeading>
    {productName && <BusinessLine label={f.t('ops.product')} value={productName} />}
    {evidence.available_milli !== undefined && evidence.unit &&
      <BusinessLine label={f.t('ops.available')} value={f.quantity(evidence.available_milli, evidence.unit)} />}
    {evidence.days_remaining != null && <BusinessLine label={f.t('intel.daysLeft')} value={f.number(evidence.days_remaining)} />}
    {evidence.average_daily_milli != null && evidence.unit &&
      <BusinessLine label={f.t('intel.dailySales')} value={f.quantity(evidence.average_daily_milli, evidence.unit)} />}
    {evidence.expiry_date && <BusinessLine label={f.t('ops.expiry')} value={f.date(evidence.expiry_date)} />}
    {evidence.cost_paise != null && <BusinessLine label={f.t('intel.costRisk')} value={f.money(evidence.cost_paise)} />}
    {evidence.expense_paise !== undefined && <BusinessLine label={f.t('intel.paidExpenses')} value={f.money(evidence.expense_paise)} />}
    {evidence.received_paise !== undefined && <BusinessLine label={f.t('intel.received')} value={f.money(evidence.received_paise)} />}
    {evidence.amount_paise !== undefined &&
      <BusinessLine label={category ? f.t(category) : f.t('ops.amount')} value={f.money(evidence.amount_paise)} />}
    <Text style={[Typography.body, ui.muted]}>{f.t(`intel.why.${tip.category}`)}</Text>
    <SecondaryButton label={f.t(actionKey)} onPress={() => router.push(destination)} />
    {footer}
  </BusinessCard>;
}

export function IntelligenceHighlights({ summary }: { summary: IntelligenceOverview }) {
  const f = useBusinessFormat();
  return <>
    <BusinessCard tone="info">
      <BusinessLine label={f.t('intel.riskCritical')} value={f.number(summary.critical_count)} />
      <BusinessLine label={f.t('intel.riskRestock')} value={f.number(summary.restock_count)} />
      <ExpiryOverview summary={summary} />
    </BusinessCard>
    {summary.recommendations.map((tip) => <TipCard key={tip.id} tip={tip} />)}
  </>;
}

export function BusinessSummaryCard({ data, language, detailed }: { data: BusinessIntelligence; language?: LanguageCode; detailed?: boolean }) {
  const f = useBusinessFormat(language);
  const { week, sales_comparison: comparison } = data;
  const highest = Math.max(1, ...data.daily_sales.map((day) => day.sales_paise));
  const nameAndMoney = (rows: BusinessIntelligence['best_products']) => rows.slice(0, 5).map((product) =>
    <BusinessLine key={product.product_id} label={f.name(product)} value={f.money(product.sales_paise)} />);
  return <>
    <BusinessCard tone="success">
      <BusinessHeading>{f.t('intel.weekSales')}</BusinessHeading>
      <BusinessLine label={f.t('intel.weekSales')} value={f.money(week.sales_paise)} />
      <BusinessLine label={f.t('intel.priorSales')} value={f.money(data.previous_week.sales_paise)} />
      <Text style={[Typography.body, ui.ink]}>{f.t(trendKeys[comparison.state], { percent: f.number(Math.abs(comparison.change_pct ?? 0)) })}</Text>
      <BusinessLine label={f.t('intel.billCount')} value={f.number(week.bill_count)} />
      {week.average_bill_paise !== null && <BusinessLine label={f.t('intel.averageBill')} value={f.money(week.average_bill_paise)} />}
      {detailed && <>
        <BusinessLine label={f.t('dashboard.sales')} value={f.money(data.today.sales_paise)} />
        <BusinessLine label={f.t('intel.monthSales')} value={f.money(data.month.sales_paise)} />
        {data.observed_days < 30 && <Text style={[Typography.body, ui.muted]}>{f.t('intel.observation', { days: f.number(data.observed_days) })}</Text>}
        {data.daily_sales.map((day) => <View key={day.date} style={styles.day}>
          <BusinessLine label={f.date(day.date)} value={f.money(day.sales_paise)} />
          <View aria-hidden style={[styles.bar, { width: `${day.sales_paise * 100 / highest}%` }]} />
        </View>)}
      </>}
    </BusinessCard>
    <BusinessCard>
      <BusinessHeading>{f.t('intel.best')}</BusinessHeading>
      {data.best_products.length ? nameAndMoney(data.best_products) : <BusinessFeedback empty />}
    </BusinessCard>
    {detailed && <BusinessCard>
      <BusinessHeading>{f.t('intel.fast')}</BusinessHeading>
      {data.fast_products.length ? nameAndMoney(data.fast_products) : <BusinessFeedback empty />}
      <BusinessHeading>{f.t('intel.salesCategories')}</BusinessHeading>
      {data.sales_categories.map((row) =>
        <BusinessLine key={row.category} label={f.t(categoryKeys[categoryValue(row.category)])} value={f.money(row.sales_paise)} />)}
    </BusinessCard>}
    <BusinessCard>
      <BusinessHeading>{f.t('intel.slow')}</BusinessHeading>
      {data.slow_products.length ? data.slow_products.slice(0, 5).map((product) =>
        <BusinessLine key={product.product_id} label={f.name(product)} value={f.number(product.available_milli / 1000) + ' ' + f.unit(product.unit)} />)
        : <BusinessFeedback empty />}
    </BusinessCard>
    <BusinessCard>
      <BusinessHeading>{f.t('intel.paidExpenses')}</BusinessHeading>
      <BusinessLine label={f.t('intel.paidExpenses')} value={f.money(week.expense_paise)} />
      <BusinessLine label={f.t('intel.received')} value={f.money(week.received_paise)} />
      <BusinessLine label={f.t('intel.netFlow')} value={f.money(week.net_flow_paise)} />
      <BusinessLine label={f.t('intel.outstanding')} value={f.money(data.outstanding_paise)} />
      {week.expense_categories.map(({ category, amount_paise }) => {
        const key = lookup(expenseKeys, category.toLowerCase());
        return <BusinessLine key={category} label={key ? f.t(key) : category} value={f.money(amount_paise)} />;
      })}
      {detailed && <>
        <Text style={[Typography.body, ui.muted]}>{f.t(trendKeys[data.expense_comparison.state], {
          percent: f.number(Math.abs(data.expense_comparison.change_pct ?? 0)),
        })}</Text>
        <BusinessLine label={f.t('ops.cash')} value={f.money(week.cash_paise)} />
        <BusinessLine label={f.t('ops.upi')} value={f.money(week.upi_paise)} />
        <BusinessLine label={f.t('ops.income')} value={f.money(week.other_income_paise)} />
      </>}
    </BusinessCard>
  </>;
}

export function IntelligenceReply({ card, language }: { card: IntelligenceCard; language: LanguageCode }) {
  if (card.section === 'stock') return card.forecasts.map((row) =>
    <ForecastCard key={row.product_id} row={row} assumptions={card.assumptions} language={language} />);
  if (card.section === 'expiry') return <>
    <BusinessCard><ExpiryOverview summary={card.expiry} language={language} /></BusinessCard>
    {card.batches.map((batch) => <ExpiryCard key={batch.batch_id} batch={batch} language={language} />)}
  </>;
  if (card.section === 'tips') return card.recommendations.map((tip) => <TipCard key={tip.id} tip={tip} language={language} />);
  return <BusinessSummaryCard data={card.business} language={language} />;
}

const styles = StyleSheet.create({
  day: { gap: Spacing.xs },
  bar: { height: 6, borderRadius: 3, backgroundColor: Colors.primary },
});
