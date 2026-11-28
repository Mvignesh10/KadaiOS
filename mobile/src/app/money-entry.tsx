import { useLocalSearchParams, useRouter } from 'expo-router';
import { useState } from 'react';

import {
  BusinessCard, BusinessFeedback, BusinessHeading, BusinessLine, BusinessPage, BusinessSelect, ConfirmActions,
  businessDate, dateValid, expenseKeys, scaledValue, useBusinessFormat, useBusinessMutation,
} from '@/components/BusinessUI';
import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { Text } from '@/components/ui/text';
import { TextInput } from '@/components/ui/fields';
import { useApp } from '@/context/AppContext';
import type { CopyKey } from '@/locales';
import type { ShopScope } from '@/types/operations';

const methods = { cash: 'ops.cash', upi: 'ops.upi' } as const;

export default function MoneyEntryScreen() {
  const { kind } = useLocalSearchParams<{ kind?: string }>();
  const { activeShop } = useApp();
  return activeShop ? <MoneyEntry key={`${activeShop.id}/${kind}`} shop={activeShop} expense={kind === 'expense'} /> : null;
}

function MoneyEntry({ shop, expense }: { shop: ShopScope; expense: boolean }) {
  const router = useRouter();
  const { t, money, date } = useBusinessFormat();
  const mutation = useBusinessMutation(shop);
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');
  const [day, setDay] = useState(businessDate);
  const [method, setMethod] = useState<keyof typeof methods>('cash');
  const [category, setCategory] = useState<keyof typeof expenseKeys>('other');
  const [error, setError] = useState<CopyKey>();
  const [review, setReview] = useState<{ amount_paise: number; transaction_date: string; payment_method: string; description: string | null; category?: string }>();
  const [saved, setSaved] = useState(false);
  const showReview = () => {
    const paise = scaledValue(amount, 2);
    if (!paise) return setError('ops.errAmount');
    if (!dateValid(day) || day < '2000-01-01' || day > businessDate()) return setError('ops.errDate');
    const title = description.trim();
    if (!expense && !title) return setError('ops.errInput');
    setError(undefined);
    setReview({ amount_paise: paise, transaction_date: day, payment_method: method,
      description: title || null, ...(expense ? { category } : {}) });
  };
  return (
    <BusinessPage title={t(expense ? 'ops.recordExpense' : 'ops.recordIncome')} back>
      {saved ? <>
        <BusinessCard tone="success"><BusinessHeading>{t(expense ? 'ops.expenseSaved' : 'ops.incomeSaved')}</BusinessHeading></BusinessCard>
        <PrimaryButton label={t('tool.money')} onPress={() => router.canGoBack() ? router.back() : router.replace('/money')} />
        <SecondaryButton label={t('ops.viewHistory')} onPress={() => router.replace('/transactions')} />
      </> : review ? <>
        <BusinessCard tone={expense ? 'warning' : 'success'}>
          <BusinessHeading>{t('ops.review')}</BusinessHeading>
          <BusinessLine label={t('ops.amount')} value={money(review.amount_paise)} />
          {expense && <BusinessLine label={t('ops.category')} value={t(expenseKeys[category])} />}
          {review.description && <BusinessLine label={t('ops.description')} value={review.description} />}
          <BusinessLine label={t('ops.date')} value={date(day)} />
          <BusinessLine label={t('ops.payment')} value={t(methods[method])} />
        </BusinessCard>
        {mutation.error && <BusinessFeedback error={mutation.error} />}
        <ConfirmActions busy={mutation.busy} uncertain={mutation.uncertain} label={t('ops.confirm')} onCancel={() => setReview(undefined)}
          onConfirm={() => { void mutation.submit(expense ? 'expenses' : 'income', review, () => setSaved(true)); }} />
      </> : <>
        <BusinessCard>
          {!expense && <Text>{t('ops.otherIncomeNote')}</Text>}
          <TextInput label={t('ops.amount')} keyboardType="decimal-pad" value={amount} onChangeText={setAmount} maxLength={16} />
          {expense && <BusinessSelect label={t('ops.category')} keys={expenseKeys} value={category} onChange={setCategory} />}
          <TextInput label={t(expense ? 'ops.descriptionOptional' : 'ops.description')} value={description} onChangeText={setDescription} maxLength={160} />
          <TextInput label={t('ops.date')} hint={t('ops.dateHint')} value={day} onChangeText={setDay} maxLength={10} />
          <BusinessSelect label={t('ops.payment')} keys={methods} value={method} onChange={setMethod} />
        </BusinessCard>
        {error && <BusinessFeedback error={error} />}
        <PrimaryButton label={t('ops.review')} onPress={showReview} />
      </>}
    </BusinessPage>
  );
}
