import { useRouter } from 'expo-router';
import { useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import {
  BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, BusinessPage, BusinessRow, BusinessSelect, ConfirmActions,
  discreteUnit, operationError, payKeys, scaledValue, useBusinessFormat, useBusinessMutation, useBusinessRead,
} from '@/components/BusinessUI';
import { IconButton, PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { TextInput } from '@/components/ui/fields';
import { useApp } from '@/context/AppContext';
import type { CopyKey } from '@/locales';
import { ApiError, businessWrite } from '@/services/api';
import { Spacing } from '@/theme/tokens';
import type { InventoryItem } from '@/types/api';
import type { BillDraft, BillQuote, Payment, Receipt, ShopScope } from '@/types/operations';

type CartRow = { item: InventoryItem; quantity: string };

function estimateLine(price: number, quantity: number) {
  return Math.floor(price / 1000) * quantity + Math.floor(((price % 1000) * quantity + 500) / 1000);
}

export default function CreateBillScreen() {
  const { activeShop } = useApp();
  return activeShop ? <CreateBill key={activeShop.id} shop={activeShop} /> : null;
}

function CreateBill({ shop }: { shop: ShopScope }) {
  const router = useRouter();
  const { publicDemo } = useApp();
  const { t, money, number, unit, name } = useBusinessFormat();
  const mutation = useBusinessMutation(shop);
  const [query, setQuery] = useState('');
  const { result, error: searchError, retry } = useBusinessRead<InventoryItem[]>(shop, 'inventory/search', { q: query.trim() });
  const [cart, setCart] = useState<CartRow[]>([]);
  const [payment, setPayment] = useState<Payment>('cash');
  const [customer, setCustomer] = useState('');
  const [error, setError] = useState<CopyKey>();
  const [review, setReview] = useState<{ draft: BillDraft; quote: BillQuote }>();
  const [previewing, setPreviewing] = useState(false);
  const loading = useRef(false);
  const updateQuantity = (product: number, quantity: string) =>
    setCart((lines) => lines.map((line) => line.item.product_id === product ? { ...line, quantity } : line));
  const quantityLabel = (milli: number, code: string) => `${number(milli / 1000)} ${unit(code)}`;
  const currentProduct = (item: InventoryItem) => result?.find((candidate) => candidate.product_id === item.product_id) ?? item;
  const estimate = cart.reduce((total, line) =>
    total + estimateLine(currentProduct(line.item).selling_price_paise, scaledValue(line.quantity, 3) ?? 0), 0);
  const close = () => {
    if (router.canGoBack()) router.back(); else router.replace('/(tabs)/billing');
  };

  const preview = async (draft: BillDraft, changed = false) => {
    if (loading.current) return;
    loading.current = true;
    setPreviewing(true);
    setError(undefined);
    try {
      const quote = await businessWrite<BillQuote>(shop, 'sales/preview', draft);
      setReview({ draft, quote });
      if (changed) setError('ops.errChanged');
    } catch (cause) {
      setReview(undefined);
      setError(operationError(cause));
      retry();
    } finally {
      setPreviewing(false);
      loading.current = false;
    }
  };
  const build = () => {
    const items = [];
    for (const { item, quantity } of cart) {
      const qty = scaledValue(quantity, 3);
      if (!qty || (discreteUnit(item.unit) && qty % 1000)) return setError('ops.errQty');
      items.push({ product_id: item.product_id, quantity_milli: qty });
    }
    if (!items.length) return setError('ops.errInput');
    void preview({ items, payment_method: payment, customer_name: payment === 'credit' && !publicDemo ? customer.trim() || null : null });
  };

  return (
    <BusinessPage title={t(review ? 'ops.billPreview' : 'billing.create')} back>
      {review ? <>
        {review.quote.items.map((line) => {
          const item = cart.find(({ item }) => item.product_id === line.product_id)?.item;
          const title = item?.name === line.product_name ? name(item) : line.product_name;
          return <BusinessCard key={line.product_id}>
            <BusinessHeading>{title}</BusinessHeading>
            <BusinessLine label={t('ops.quantity')} value={quantityLabel(line.quantity_milli, line.unit)} />
            <BusinessLine label={t('ops.sellPrice')} value={money(line.unit_price_paise)} />
            <BusinessLine label={t('ops.lineTotal')} value={money(line.line_total_paise)} />
          </BusinessCard>;
        })}
        <BusinessCard tone="success">
          <BusinessLine label={t('ops.total')} value={money(review.quote.total_paise)} />
          <BusinessLine label={t('ops.payment')} value={t(payKeys[review.quote.payment_method])} />
          {review.quote.customer_name && <BusinessLine label={t('ops.customer')} value={review.quote.customer_name} />}
        </BusinessCard>
        {(error || (mutation.error && mutation.error !== 'ops.errChanged')) && <BusinessFeedback error={error ?? mutation.error} />}
        <ConfirmActions busy={mutation.busy || previewing} uncertain={mutation.uncertain} label={t('ops.confirmBill')}
          cancelLabel={t('ops.editBill')} onCancel={() => { setError(undefined); setReview(undefined); }}
          onConfirm={() => {
            const { draft, quote } = review;
            void mutation.submit<Receipt>('sales/confirm', { ...draft, quote: quote.quote }, (receipt) => {
              router.replace({ pathname: '/receipt', params: { id: receipt.id, saved: '1' } });
            }, 'POST', (cause) => {
              if (cause instanceof ApiError && cause.code === 'PRICE_CHANGED') void preview(draft, true);
            });
          }} />
        <SecondaryButton label={t('ops.cancel')} disabled={mutation.busyOrUncertain || previewing} onPress={close} />
      </> : <>
        <BusinessHeading>{t('ops.cart')}</BusinessHeading>
        {!cart.length && <BusinessFeedback empty />}
        {cart.map(({ item, quantity }) => {
          const current = currentProduct(item);
          const qty = scaledValue(quantity, 3) ?? 0;
          const step = discreteUnit(current.unit) ? 1000 : 500;
          return <BusinessCard key={item.product_id}>
            <BusinessHeading>{name(current)}</BusinessHeading>
            <BusinessLine label={t('ops.sellPrice')} value={money(current.selling_price_paise)} />
            <BusinessLine label={t('ops.available')} value={quantityLabel(current.available_quantity_milli, current.unit)} />
            <BusinessLine label={t('ops.lineTotal')} value={money(estimateLine(current.selling_price_paise, qty))} />
            <TextInput label={`${t('ops.quantity')} · ${name(current)}`} value={quantity} maxLength={16}
              editable={!previewing} keyboardType={discreteUnit(current.unit) ? 'number-pad' : 'decimal-pad'}
              error={qty > current.available_quantity_milli ? t('ops.errStock') : undefined}
              onChangeText={(value) => updateQuantity(item.product_id, value)} />
            <View style={styles.controls}>
              <IconButton label={`${t('ops.decrease')} · ${name(current)}`} icon="remove-outline" disabled={previewing || qty <= step}
                onPress={() => updateQuantity(item.product_id, String((qty - step) / 1000))} />
              <IconButton label={`${t('ops.increase')} · ${name(current)}`} icon="add-outline"
                disabled={previewing || qty >= current.available_quantity_milli}
                onPress={() => updateQuantity(item.product_id, String(Math.min(current.available_quantity_milli, qty + step) / 1000))} />
              <SecondaryButton label={`${t('ops.remove')} · ${name(current)}`} disabled={previewing}
                onPress={() => setCart((lines) => lines.filter((line) => line.item.product_id !== item.product_id))} />
            </View>
          </BusinessCard>;
        })}
        {!!cart.length && <BusinessCard tone="success"><BusinessLine label={t('ops.estimatedTotal')} value={money(estimate)} /></BusinessCard>}
        <BusinessSelect label={t('ops.payment')} keys={payKeys} value={payment} onChange={setPayment} disabled={previewing} />
        {payment === 'credit' && !publicDemo && <TextInput label={t('ops.customerOptional')} value={customer} onChangeText={setCustomer}
          maxLength={100} editable={!previewing} />}
        {payment === 'upi' && <BusinessLine label={t('ops.upiNote')} value="" />}
        {(error || mutation.error) && <BusinessFeedback error={error ?? mutation.error} />}
        <PrimaryButton label={t('ops.billPreview')} disabled={!cart.length} loading={previewing} onPress={build} />
        <TextInput label={t('ops.findProduct')} value={query} onChangeText={setQuery} maxLength={100} editable={!previewing} />
        {(!result?.length || searchError) && <BusinessFeedback empty={!!result} error={searchError} retry={retry} />}
        {result?.map((item) => {
          const selected = cart.some((line) => line.item.product_id === item.product_id);
          return <BusinessRow key={item.product_id} icon={selected ? 'checkmark-circle-outline' : 'cube-outline'}
            tone={item.available_quantity_milli ? 'info' : 'warning'} title={name(item)}
            detail={item.available_quantity_milli ? quantityLabel(item.available_quantity_milli, item.unit) : t('attention.out')}
            value={money(item.selling_price_paise)} onPress={!item.available_quantity_milli || selected || previewing ? undefined : () => {
              setCart((lines) => [...lines, { item, quantity: String(Math.min(1000, item.available_quantity_milli) / 1000) }]);
            }} />;
        })}
      </>}
    </BusinessPage>
  );
}

const styles = StyleSheet.create({ controls: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs } });
