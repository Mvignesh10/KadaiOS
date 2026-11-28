import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';

import {
  BusinessCard, BusinessFeedback, BusinessPage, BusinessSelect, businessDate, categoryKeys, categoryValue, dateValid,
  discreteUnit, scaledValue, stockUnitKeys, useBusinessMutation, useBusinessRead,
} from '@/components/BusinessUI';
import { PrimaryButton } from '@/components/ui/buttons';
import { TextInput } from '@/components/ui/fields';
import { useApp } from '@/context/AppContext';
import { useCopy, type CopyKey } from '@/locales';
import type { InventoryItem } from '@/types/api';
import type { ProductDetails, ShopScope } from '@/types/operations';

export default function ProductFormScreen() {
  const { activeShop } = useApp();
  const { id } = useLocalSearchParams<{ id?: string }>();
  if (!activeShop) return null;
  return id ? <LoadEditor key={`${activeShop.id}/${id}`} shop={activeShop} id={id} />
    : <ProductForm key={activeShop.id} shop={activeShop} />;
}

function LoadEditor({ shop, id }: { shop: ShopScope; id: string }) {
  const t = useCopy();
  const { result, error, retry } = useBusinessRead<ProductDetails>(shop, `products/${encodeURIComponent(id)}`);
  return result ? <ProductForm shop={shop} product={result.product} />
    : <BusinessPage title={t('ops.editProduct')} back><BusinessFeedback error={error} retry={retry} /></BusinessPage>;
}

function ProductForm({ shop, product }: { shop: ShopScope; product?: InventoryItem }) {
  const router = useRouter();
  const t = useCopy();
  const mutation = useBusinessMutation(shop);
  const [error, setError] = useState<CopyKey>();
  const [name, setName] = useState(product?.name ?? '');
  const [category, setCategory] = useState(product ? categoryValue(product.category) : 'grocery');
  const [unit, setUnit] = useState<keyof typeof stockUnitKeys>('pack');
  const [buy, setBuy] = useState(product ? String(product.purchase_price_paise / 100) : '');
  const [sell, setSell] = useState(product ? String(product.selling_price_paise / 100) : '');
  const [opening, setOpening] = useState('0');
  const [threshold, setThreshold] = useState(product ? String(product.low_stock_threshold_milli / 1000) : '0');
  const [expiry, setExpiry] = useState('');
  const [barcode, setBarcode] = useState(product?.barcode ?? '');
  const actualUnit = product?.unit ?? unit;
  const readOnly = mutation.busyOrUncertain || !!product?.archived_at;
  const numberProps = { editable: !readOnly, keyboardType: 'decimal-pad' as const, maxLength: 16 };
  const save = () => {
    const buyPaise = scaledValue(buy, 2);
    const sellPaise = scaledValue(sell, 2);
    const low = scaledValue(threshold, 3);
    const quantity = product ? 0 : scaledValue(opening, 3);
    const expiryDate = expiry.trim();
    if (!name.trim()) return setError('ops.errInput');
    if (buyPaise === null || !sellPaise) return setError('ops.errPrice');
    if (quantity === null || low === null || (discreteUnit(actualUnit) && (low % 1000 || quantity % 1000))
      || (expiryDate && !quantity)) return setError('ops.errQty');
    if (expiryDate && (!dateValid(expiryDate) || expiryDate < businessDate())) return setError('ops.errDate');
    setError(undefined);
    const fields = {
      name: name.trim(), category, purchase_price_paise: buyPaise, selling_price_paise: sellPaise,
      low_stock_threshold_milli: low, barcode: barcode.trim() || null,
    };
    const body = product ? fields : { ...fields, unit, opening_stock_milli: quantity, expiry_date: expiryDate || null };
    void mutation.submit<{ product_id: number }>(product ? `products/${product.product_id}` : 'products', body, (result) => {
      if (product && router.canGoBack()) router.back();
      else router.replace({ pathname: '/product', params: { id: result.product_id } });
    }, product ? 'PUT' : 'POST');
  };
  return (
    <BusinessPage title={t(product ? 'ops.editProduct' : 'ops.addProduct')} back>
      <BusinessCard>
        <TextInput label={t('ops.productName')} value={name} onChangeText={setName} editable={!readOnly} maxLength={100} />
        <BusinessSelect label={t('ops.category')} keys={categoryKeys} value={category} onChange={setCategory} disabled={readOnly} />
        {!product && <BusinessSelect label={t('ops.unit')} keys={stockUnitKeys} value={unit} onChange={setUnit} disabled={readOnly} />}
        <TextInput label={t('ops.buyPrice')} value={buy} onChangeText={setBuy} {...numberProps} />
        <TextInput label={t('ops.sellPrice')} value={sell} onChangeText={setSell} {...numberProps} />
        {!product && <TextInput label={t('ops.opening')} value={opening} onChangeText={setOpening} {...numberProps} />}
        <TextInput label={t('ops.threshold')} value={threshold} onChangeText={setThreshold} {...numberProps} />
        {!product && <TextInput label={t('ops.expiryOptional')} hint={t('ops.dateHint')} value={expiry} onChangeText={setExpiry} maxLength={10} editable={!readOnly} />}
        <TextInput label={t('ops.barcodeOptional')} value={barcode} onChangeText={setBarcode} maxLength={65} editable={!readOnly} />
      </BusinessCard>
      {(error || mutation.error) && <BusinessFeedback error={error ?? mutation.error} />}
      <PrimaryButton label={t(mutation.uncertain ? 'ops.retrySave' : 'ops.saveProduct')} loading={mutation.busy}
        disabled={!!product?.archived_at} onPress={save} />
    </BusinessPage>
  );
}
