import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';

import {
  BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, BusinessPage, BusinessRow, ConfirmActions,
  categoryKeys, categoryValue, movementKeys, reasonKeys, useBusinessFormat, useBusinessMutation, useBusinessRead,
} from '@/components/BusinessUI';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { useApp } from '@/context/AppContext';
import type { ProductDetails, ShopScope } from '@/types/operations';

export default function ProductScreen() {
  const { activeShop } = useApp();
  const { id, batch } = useLocalSearchParams<{ id: string; batch?: string }>();
  return activeShop && id ? <Details key={`${activeShop.id}/${id}/${batch ?? ''}`} shop={activeShop} id={id} batch={batch} /> : null;
}

function Details({ shop, id, batch }: { shop: ShopScope; id: string; batch?: string }) {
  const router = useRouter();
  const { t, money, number, name, date, time, unit } = useBusinessFormat();
  const { result, error, retry } = useBusinessRead<ProductDetails>(shop, `products/${encodeURIComponent(id)}`);
  const mutation = useBusinessMutation(shop);
  const [confirming, setConfirming] = useState(false);
  const product = result?.product;
  const displayedBatches = result?.batches.filter((item) => !batch || String(item.id) === batch) ?? [];
  const quantity = (milli: number) => `${number(milli / 1000)} ${unit(product?.unit ?? '')}`;
  return (
    <BusinessPage title={batch ? t('intel.batchDetails') : product ? name(product) : t('ops.product')} back>
      {!result || !product ? <BusinessFeedback error={error} retry={retry} /> : <>
        <BusinessCard tone="info">
          <BusinessLine label={t('ops.status')} value={t(product.archived_at ? 'ops.archived' : !product.available_quantity_milli
            ? 'attention.out' : product.is_low_stock ? 'attention.low' : 'ops.inStock')} />
          <BusinessLine label={t('ops.category')} value={t(categoryKeys[categoryValue(product.category)])} />
          <BusinessLine label={t('ops.sellPrice')} value={money(product.selling_price_paise)} />
          <BusinessLine label={t('ops.buyPrice')} value={money(product.purchase_price_paise)} />
          <BusinessLine label={t('ops.available')} value={quantity(product.available_quantity_milli)} />
          <BusinessLine label={t('ops.physical')} value={quantity(product.quantity_milli)} />
          <BusinessLine label={t('attention.expired')} value={quantity(product.expired_quantity_milli)} />
          <BusinessLine label={t('ops.threshold')} value={quantity(product.low_stock_threshold_milli)} />
          {product.barcode && <BusinessLine label={t('ops.barcode')} value={product.barcode} />}
        </BusinessCard>
        {!product.archived_at && (confirming ? <BusinessCard tone="warning">
          <BusinessHeading>{t('ops.confirmArchive')}</BusinessHeading>
          {mutation.error && <BusinessFeedback error={mutation.error} />}
          <ConfirmActions busy={mutation.busy} uncertain={mutation.uncertain} label={t('ops.archive')}
            onCancel={() => setConfirming(false)} onConfirm={() => {
              void mutation.submit(`products/${id}/archive`, {}, () => router.replace('/(tabs)/inventory'));
            }} />
        </BusinessCard> : <>
          <PrimaryButton label={t('ops.addStock')} icon="add-outline" onPress={() => router.push({ pathname: '/stock-change', params: { id, mode: 'add' } })} />
          <SecondaryButton label={t('ops.adjustStock')} onPress={() => router.push({ pathname: '/stock-change', params: { id, mode: 'adjust' } })} />
          <SecondaryButton label={t('ops.editProduct')} onPress={() => router.push({ pathname: '/product-form', params: { id } })} />
          <SecondaryButton label={t('ops.archive')} onPress={() => setConfirming(true)} />
        </>)}
        <BusinessHeading>{t('ops.batches')}</BusinessHeading>
        {!displayedBatches.length && <BusinessFeedback empty />}
        {displayedBatches.map((batch) => (
          <BusinessCard key={batch.id}>
            <BusinessLine label={t('ops.quantity')} value={quantity(batch.quantity_milli)} />
            <BusinessLine label={t('ops.purchaseDate')} value={date(batch.purchase_date)} />
            <BusinessLine label={t('ops.expiry')} value={batch.expiry_date ? date(batch.expiry_date) : t('ops.noExpiry')} />
            {batch.purchase_price_paise !== null && <BusinessLine label={t('ops.buyPrice')} value={money(batch.purchase_price_paise)} />}
            {batch.is_expired && <BusinessHeading>{t('attention.expired')}</BusinessHeading>}
          </BusinessCard>
        ))}
        <BusinessHeading>{t('ops.movements')}</BusinessHeading>
        {!result.movements.length && <BusinessFeedback empty />}
        {result.movements.map((move) => <BusinessRow key={move.id} icon="swap-vertical-outline"
          title={t(move.reason ? reasonKeys[move.reason] : movementKeys[move.kind])}
          detail={`${time(move.occurred_at)}${move.previous_quantity_milli !== null && move.updated_quantity_milli !== null
            ? ` · ${quantity(move.previous_quantity_milli)} → ${quantity(move.updated_quantity_milli)}` : ''}`}
          value={`${move.quantity_delta_milli > 0 ? '+' : ''}${quantity(move.quantity_delta_milli)}`} />)}
      </>}
    </BusinessPage>
  );
}
