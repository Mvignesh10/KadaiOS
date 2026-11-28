import { useRouter } from 'expo-router';
import { useState } from 'react';

import {
  BusinessCard, BusinessFeedback, BusinessLine, BusinessPage, BusinessRow, BusinessSelect, categoryKeys, categoryValue,
  useBusinessFormat, useBusinessRead,
} from '@/components/BusinessUI';
import { PrimaryButton } from '@/components/ui/buttons';
import { TextInput } from '@/components/ui/fields';
import { useApp } from '@/context/AppContext';
import type { InventoryItem } from '@/types/api';
import type { ShopScope } from '@/types/operations';

const statusKeys = { all: 'ops.all', low: 'attention.low', out: 'attention.out', near: 'attention.near', expired: 'attention.expired' } as const;
const categories = { all: 'ops.all', ...categoryKeys } as const;

export default function InventoryScreen() {
  const { activeShop } = useApp();
  return activeShop ? <StockList key={activeShop.id} shop={activeShop} /> : null;
}

function StockList({ shop }: { shop: ShopScope }) {
  const router = useRouter();
  const { t, money, number, name, unit } = useBusinessFormat();
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<keyof typeof categories>('all');
  const [status, setStatus] = useState<keyof typeof statusKeys>('all');
  const { result, error, retry } = useBusinessRead<InventoryItem[]>(shop, 'inventory/search');
  const searching = query.trim() !== '' || category !== 'all' || status !== 'all';
  const search = useBusinessRead<InventoryItem[]>(shop, 'inventory/search', {
    q: query.trim(), ...(category !== 'all' ? { category } : {}), ...(status !== 'all' ? { status } : {}),
  });
  const visible = searching ? search.result : result;
  const refresh = () => { retry(); if (searching) search.retry(); };
  return (
    <BusinessPage title={t('inventory.title')} onRefresh={refresh} refreshing={!result && !error}>
      <PrimaryButton label={t('ops.addProduct')} icon="add-outline" onPress={() => router.push('/product-form')} />
      {result && <BusinessCard tone="info">
        <BusinessLine label={t('ops.products')} value={number(result.length)} />
        <BusinessLine label={t('attention.low')} value={number(result.filter((item) => item.is_low_stock && item.available_quantity_milli > 0).length)} />
        <BusinessLine label={t('attention.out')} value={number(result.filter((item) => !item.available_quantity_milli).length)} />
        <BusinessLine label={t('attention.near')} value={number(result.filter((item) => item.is_near_expiry).length)} />
      </BusinessCard>}
      <TextInput label={t('ops.findProduct')} value={query} onChangeText={setQuery} maxLength={100} />
      <BusinessSelect label={t('ops.category')} keys={categories} value={category} onChange={setCategory} />
      <BusinessSelect label={t('ops.status')} keys={statusKeys} value={status} onChange={setStatus} />
      {(!visible?.length || (searching ? search.error : error)) &&
        <BusinessFeedback error={searching ? search.error : error} retry={refresh} empty={!!visible} />}
      {visible?.map((item) => {
        const out = !item.available_quantity_milli;
        const labels = [
          t(categoryKeys[categoryValue(item.category)]),
          t(out ? 'attention.out' : item.is_low_stock ? 'attention.low' : 'ops.inStock'),
          item.is_near_expiry ? t('attention.near') : '',
          item.expired_quantity_milli ? t('attention.expired') : '',
        ].filter(Boolean);
        return <BusinessRow key={item.product_id} icon="cube-outline" title={name(item)}
          tone={out ? 'error' : item.is_low_stock || item.is_near_expiry ? 'warning' : 'info'}
          value={`${money(item.selling_price_paise)} · ${number(item.available_quantity_milli / 1000)} ${unit(item.unit)}`}
          detail={labels.join(' · ')}
          onPress={() => router.push({ pathname: '/product', params: { id: item.product_id } })} />;
      })}
    </BusinessPage>
  );
}
