import type { IconName } from '@/theme/features';
import type { CopyKey } from '@/locales';

export const SHOP_CATEGORIES = [
  { value: 'Kirana & Grocery', key: 'category.grocery' },
  { value: 'General Provisions', key: 'category.provisions' },
  { value: 'Fresh Produce', key: 'category.produce' },
  { value: 'Dairy & Bakery', key: 'category.dairy' },
  { value: 'Supermarket', key: 'category.supermarket' },
] as const;

export const BUSINESS_TYPES = [
  { value: 'Grocery and provision store', key: 'category.provisionStore', icon: 'basket-outline', color: '#DDF3DD' },
  { value: 'Vegetable and fruit shop', key: 'category.vegetables', icon: 'leaf-outline', color: '#FFF0C4' },
  { value: 'Street vendor', key: 'category.vendor', icon: 'cart-outline', color: '#FFE1DC' },
  { value: 'Tea shop', key: 'category.tea', icon: 'cafe-outline', color: '#E3EEFF' },
  { value: 'Bakery', key: 'category.bakery', icon: 'restaurant-outline', color: '#FFEADB' },
  { value: 'Clothing shop', key: 'category.clothing', icon: 'shirt-outline', color: '#EEE4FF' },
  { value: 'General retail shop', key: 'category.retail', icon: 'storefront-outline', color: '#D9F3ED' },
  { value: 'Other small business', key: 'category.other', icon: 'grid-outline', color: '#EAF0F4' },
] as const satisfies readonly { value: string; key: CopyKey; icon: IconName; color: string }[];

export function shopCategoryKey(value: string) {
  if (value === 'Fresh Produce & Staples') return 'category.produce';
  return [...SHOP_CATEGORIES, ...BUSINESS_TYPES].find((category) => category.value === value)?.key;
}
