import { useState } from 'react';

import { BusinessCard, BusinessFeedback, BusinessLine, BusinessPage, BusinessSelect, useBusinessFormat, useBusinessRead, operationError } from '@/components/BusinessUI';
import { ForecastCard, stockRiskKeys } from '@/components/IntelligenceCards';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { TextInput } from '@/components/ui/fields';
import { useApp } from '@/context/AppContext';
import type { CopyKey } from '@/locales';
import { businessWrite } from '@/services/api';
import type { RestockPreferences, StockIntelligence, StockRisk } from '@/types/intelligence';
import type { ShopScope } from '@/types/operations';

const filters = { all: 'ops.all', out: 'attention.out', ...stockRiskKeys } as const;
const rank: StockRisk[] = ['critical', 'restock_soon', 'monitor', 'insufficient_data', 'healthy'];
const fields = { supplier_days: 'intel.delivery', buffer_days: 'intel.buffer', coverage_days: 'intel.coverage' } as const;

export default function StockWarnings() {
  const { activeShop } = useApp();
  return activeShop && <Warnings key={activeShop.id} shop={activeShop} />;
}

function Warnings({ shop }: { shop: ShopScope }) {
  const { t } = useBusinessFormat();
  const { refreshDashboard } = useApp();
  const data = useBusinessRead<StockIntelligence>(shop, 'intelligence/stockout');
  const [filter, setFilter] = useState<keyof typeof filters>('all');
  const [editing, setEditing] = useState(false);
  const products = data.result?.products.filter((row) => filter === 'all' || (filter === 'out' ? row.available_milli === 0 : row.risk === filter))
    .sort((a, b) => rank.indexOf(a.risk) - rank.indexOf(b.risk) || (a.days_remaining ?? Infinity) - (b.days_remaining ?? Infinity));
  return <BusinessPage title={t('feature.stockWarnings')} back onRefresh={data.retry} refreshing={!data.result && !data.error}>
    {!data.result || data.error ? <BusinessFeedback error={data.error} retry={data.retry} /> : <>
      <SecondaryButton label={t('intel.editPreferences')} onPress={() => setEditing(!editing)} />
      {editing && <Preferences shop={shop} initial={data.result.assumptions} done={() => {
        setEditing(false);
        data.retry();
        void refreshDashboard();
      }} />}
      <BusinessSelect label={t('ops.status')} keys={filters} value={filter} onChange={setFilter} />
      {!products?.length && <BusinessFeedback empty />}
      {products?.map((row) => <ForecastCard key={row.product_id} row={row} assumptions={data.result!.assumptions} />)}
    </>}
  </BusinessPage>;
}

function Preferences({ shop, initial, done }: { shop: ShopScope; initial: RestockPreferences; done: () => void }) {
  const { t } = useBusinessFormat();
  const [values, setValues] = useState({
    supplier_days: String(initial.supplier_days), buffer_days: String(initial.buffer_days), coverage_days: String(initial.coverage_days),
  });
  const [error, setError] = useState<CopyKey>();
  const [busy, setBusy] = useState(false);
  const save = async () => {
    const entries = Object.entries(values);
    if (entries.some(([, value]) => !/^\d{1,2}$/.test(value))) return setError('ops.errInput');
    const body = Object.fromEntries(entries.map(([key, value]) => [key, Number(value)]));
    setBusy(true);
    setError(undefined);
    try {
      await businessWrite(shop, 'intelligence/preferences', body, 'PUT');
      done();
    } catch (failure) {
      setError(operationError(failure));
    } finally {
      setBusy(false);
    }
  };
  return <BusinessCard tone="info">
    <BusinessLine label={t('intel.editPreferences')} value={t('intel.planning')} />
    {(Object.keys(fields) as (keyof typeof fields)[]).map((key) =>
      <TextInput key={key} label={t(fields[key])} value={values[key]} editable={!busy} keyboardType="number-pad"
        maxLength={2} onChangeText={(value) => setValues({ ...values, [key]: value })} />)}
    {error && <BusinessFeedback error={error} />}
    <PrimaryButton label={t('prefs.save')} loading={busy} onPress={() => void save()} />
  </BusinessCard>;
}
