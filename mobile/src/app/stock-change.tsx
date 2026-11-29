import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';

import {
  BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, BusinessPage, BusinessSelect, ConfirmActions,
  businessDate, dateValid, discreteUnit, reasonKeys, scaledValue, useBusinessFormat, useBusinessMutation, useBusinessRead,
} from '@/components/BusinessUI';
import { PrimaryButton } from '@/components/ui/buttons';
import { TextInput } from '@/components/ui/fields';
import { useApp } from '@/context/AppContext';
import type { CopyKey } from '@/locales';
import type { InventoryItem } from '@/types/api';
import type { ProductDetails, ShopScope } from '@/types/operations';

const modes = { remove: 'ops.removeQty', set: 'ops.setQty' } as const;

export default function StockChangeScreen() {
  const { activeShop } = useApp();
  const { id, mode, reason } = useLocalSearchParams<{ id: string; mode: string; reason?: string }>();
  return activeShop && id ? <Loader key={`${activeShop.id}/${id}/${mode}/${reason}`} shop={activeShop} id={id}
    adding={mode === 'add'} expired={reason === 'expired'} /> : null;
}

function Loader({ shop, id, adding, expired }: { shop: ShopScope; id: string; adding: boolean; expired: boolean }) {
  const { t } = useBusinessFormat();
  const { result, error, retry } = useBusinessRead<ProductDetails>(shop, `products/${encodeURIComponent(id)}`);
  return result ? <StockChange shop={shop} product={result.product} adding={adding} expired={expired} />
    : <BusinessPage title={t(adding ? 'ops.addStock' : 'ops.adjustStock')} back><BusinessFeedback error={error} retry={retry} /></BusinessPage>;
}

function StockChange({ shop, product, adding, expired }: { shop: ShopScope; product: InventoryItem; adding: boolean; expired: boolean }) {
  const router = useRouter();
  const { t, name, unit, number, money, date } = useBusinessFormat();
  const mutation = useBusinessMutation(shop);
  const [quantity, setQuantity] = useState('');
  const [price, setPrice] = useState('');
  const [purchase, setPurchase] = useState(businessDate);
  const [expiry, setExpiry] = useState('');
  const [mode, setMode] = useState<keyof typeof modes>('remove');
  const [reason, setReason] = useState<keyof typeof reasonKeys>(expired ? 'expired' : 'damage');
  const [error, setError] = useState<CopyKey>();
  const [review, setReview] = useState<{ body: object; qty: number; price: number | null; after: number }>();
  const formatQuantity = (milli: number) => `${number(milli / 1000)} ${unit(product.unit)}`;
  const validate = () => {
    const qty = scaledValue(quantity, 3);
    const purchasePrice = price.trim() ? scaledValue(price, 2) : null;
    const amount = product.quantity_milli;
    const after = qty === null ? 0 : adding ? amount + qty : mode === 'set' ? qty : amount - qty;
    if (qty === null || (discreteUnit(product.unit) && qty % 1000) || (qty === 0 && (adding || mode === 'remove'))
        || after < 0 || (!adding && (after === amount || (after > amount && reason !== 'other' && reason !== 'recount')))) {
      return setError('ops.errQty');
    }
    if (adding && price.trim() && purchasePrice === null) return setError('ops.errPrice');
    if (adding && (!dateValid(purchase) || purchase > businessDate()
        || (expiry.trim() && (!dateValid(expiry.trim()) || expiry.trim() < purchase)))) return setError('ops.errDate');
    setError(undefined);
    setReview({
      body: {
        product_id: product.product_id, quantity_milli: qty,
        ...(adding ? { purchase_price_paise: purchasePrice, purchase_date: purchase, expiry_date: expiry.trim() || null } : { mode, reason }),
      },
      qty, price: purchasePrice, after,
    });
  };
  return (
    <BusinessPage title={t(adding ? 'ops.addStock' : 'ops.adjustStock')} back>
      <BusinessCard tone="info">
        <BusinessHeading>{name(product)}</BusinessHeading>
        <BusinessLine label={t('ops.physical')} value={formatQuantity(product.quantity_milli)} />
      </BusinessCard>
      {product.archived_at ? <BusinessFeedback error="ops.errArchived" /> : review ? <>
        <BusinessCard tone="warning">
          <BusinessHeading>{t('ops.review')}</BusinessHeading>
          <BusinessLine label={t('ops.quantity')} value={formatQuantity(review.qty)} />
          <BusinessLine label={t('ops.afterStock')} value={formatQuantity(review.after)} />
          {adding ? <>
            {review.price !== null && <BusinessLine label={t('ops.buyPrice')} value={money(review.price)} />}
            <BusinessLine label={t('ops.purchaseDate')} value={date(purchase)} />
            <BusinessLine label={t('ops.expiry')} value={expiry.trim() ? date(expiry.trim()) : t('ops.noExpiry')} />
          </> : <BusinessLine label={t('ops.reason')} value={t(reasonKeys[reason])} />}
        </BusinessCard>
        {mutation.error && <BusinessFeedback error={mutation.error} />}
        <ConfirmActions busy={mutation.busy} uncertain={mutation.uncertain} label={t('ops.confirm')}
          onCancel={() => setReview(undefined)} onConfirm={() => {
            void mutation.submit(adding ? 'inventory/add' : 'inventory/adjust', review.body, () => {
              if (router.canGoBack()) router.back();
              else router.replace({ pathname: '/product', params: { id: product.product_id } });
            });
          }} />
      </> : <>
        <BusinessCard>
          {!adding && <>
            <BusinessSelect label={t('ops.adjustStock')} keys={modes} value={mode} onChange={setMode} />
            <BusinessSelect label={t('ops.reason')} keys={reasonKeys} value={reason} onChange={setReason} />
          </>}
          <TextInput label={t(!adding && mode === 'set' ? 'ops.setQty' : 'ops.quantity')} value={quantity} onChangeText={setQuantity}
            keyboardType={discreteUnit(product.unit) ? 'number-pad' : 'decimal-pad'} maxLength={16} />
          {adding && <>
            <TextInput label={t('ops.buyOptional')} value={price} onChangeText={setPrice} keyboardType="decimal-pad" maxLength={16} />
            <TextInput label={t('ops.purchaseDate')} hint={t('ops.dateHint')} value={purchase} onChangeText={setPurchase} maxLength={10} />
            <TextInput label={t('ops.expiryOptional')} hint={t('ops.dateHint')} value={expiry} onChangeText={setExpiry} maxLength={10} />
          </>}
        </BusinessCard>
        {error && <BusinessFeedback error={error} />}
        <PrimaryButton label={t('ops.review')} onPress={validate} />
      </>}
    </BusinessPage>
  );
}
