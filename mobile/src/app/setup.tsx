import { Image } from 'expo-image';
import { Redirect, useLocalSearchParams, useRouter } from 'expo-router';
import { useRef, useState, type ReactNode } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { Text } from '@/components/ui/text';
import { SafeAreaView } from 'react-native-safe-area-context';

import { PrimaryButton, SecondaryButton } from '@/components/ui/buttons';
import { SelectInput, TextInput } from '@/components/ui/fields';
import { AppLogo, ScreenHeader } from '@/components/ui/navigation';
import { Icon, ui } from '@/components/ui/shared';
import { BUSINESS_TYPES, shopCategoryKey } from '@/constants/business-categories';
import { getLanguageOption, SUPPORTED_LANGUAGES } from '@/constants/languages';
import { useApp } from '@/context/AppContext';
import { useCopy, type CopyKey } from '@/locales';
import { ApiError } from '@/services/api';
import { BrandColors, Colors, Radius, Spacing, Touch } from '@/theme/tokens';
import { Typography } from '@/theme/typography';
import type { Account, LanguageCode } from '@/types/api';

const OTHER = BUSINESS_TYPES[BUSINESS_TYPES.length - 1].value;
const shopIllustration = require('../../assets/illustrations/neighbourhood-shop.svg');
const languages = SUPPORTED_LANGUAGES.map(({ code, nativeName }) => ({ value: code, label: nativeName }));
const clock = /^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/;
const mobileNumber = /^(?:\+91|91|0)?[6-9][0-9]{9}$/;

function OnboardingPage({ step, title, description, onBack, children, editing }: {
  step: number;
  title: string;
  description?: string;
  onBack?: () => void;
  children: ReactNode;
  editing?: boolean;
}) {
  const t = useCopy();
  const stages = ['onboard.account', 'onboard.details', 'onboard.preferences'] as const;
  return (
    <SafeAreaView style={styles.screen}>
      <KeyboardAvoidingView style={styles.screen} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <AppLogo />
          {!editing && (
            <View style={styles.progress} role="progressbar" aria-label={t('onboard.progress', { current: step, total: 3 })} aria-valuemin={0} aria-valuemax={3} aria-valuenow={step}>
              {stages.map((key, index) => (
                <View key={key} style={styles.progressItem}>
                  <View style={[styles.progressBar, index < step && styles.progressActive]} />
                  <Text style={[Typography.caption, index < step ? styles.green : ui.muted]}>{t(key)}</Text>
                </View>
              ))}
            </View>
          )}
          <ScreenHeader title={title} description={description} onBack={onBack} backLabel={t('common.back')} />
          {children}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

function FormError({ message }: { message: string }) {
  return <Text aria-live="polite" style={[Typography.body, styles.error]}>{message}</Text>;
}

function AccountForm({ login, onBack }: { login: boolean; onBack: () => void }) {
  const t = useCopy();
  const { authenticate } = useApp();
  const [signingIn, setSigningIn] = useState(login);
  const [ownerName, setOwnerName] = useState('');
  const [mobile, setMobile] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [attempted, setAttempted] = useState(false);
  const [error, setError] = useState<CopyKey | null>(null);
  const locked = useRef(false);
  const invalidName = !signingIn && ownerName.trim().length < 2;
  const invalidMobile = !mobileNumber.test(mobile.trim().replace(/[ ()-]/g, ''));
  const invalidPassword = password.length < (signingIn ? 1 : 8);

  async function submit() {
    if (locked.current) return;
    setAttempted(true);
    setError(null);
    if (invalidName || invalidMobile || invalidPassword) return;
    locked.current = true;
    setBusy(true);
    try {
      await authenticate({ mobile: mobile.trim(), password }, signingIn ? undefined : ownerName.trim());
    } catch (cause) {
      const code = cause instanceof ApiError ? cause.code : '';
      if (cause instanceof ApiError && cause.isConnectionError) {
        setError('error.connection');
      } else {
        setError(code === 'duplicate_mobile' ? 'auth.duplicate' : code === 'bad_credentials' ? 'auth.invalid' : 'auth.failed');
      }
    } finally {
      locked.current = false;
      setBusy(false);
    }
  }

  return (
    <OnboardingPage step={1} title={t(signingIn ? 'auth.login' : 'auth.register')} description={t('auth.description')} onBack={busy ? undefined : onBack}>
      <View style={ui.card}>
        {!signingIn && <TextInput label={t('profile.owner')} value={ownerName} onChangeText={setOwnerName} autoComplete="name" maxLength={100} editable={!busy} error={attempted && invalidName ? t('auth.enterName') : undefined} />}
        <TextInput label={t('auth.mobile')} hint={t('auth.mobileHint')} placeholder="+91 60000 00000" value={mobile} onChangeText={setMobile} inputMode="tel" autoComplete="tel" maxLength={30} editable={!busy} error={attempted && invalidMobile ? t('auth.mobileHint') : undefined} />
        <TextInput label={t('auth.password')} hint={signingIn ? undefined : t('auth.passwordHint')} value={password} onChangeText={setPassword} secureTextEntry autoCapitalize="none" autoComplete={signingIn ? 'current-password' : 'new-password'} maxLength={128} editable={!busy} error={attempted && invalidPassword ? t(signingIn ? 'auth.enterPassword' : 'auth.passwordHint') : undefined} onSubmitEditing={() => void submit()} />
        {error && <FormError message={t(error)} />}
        <PrimaryButton label={t(signingIn ? 'auth.login' : 'auth.register')} icon={signingIn ? 'log-in-outline' : 'person-add-outline'} loading={busy} onPress={() => void submit()} />
      </View>
      <SecondaryButton label={t(signingIn ? 'auth.newAccount' : 'auth.haveAccount')} onPress={() => { setSigningIn(!signingIn); setError(null); setAttempted(false); }} disabled={busy} />
    </OnboardingPage>
  );
}

function BusinessForm({ account, edit, onBack }: { account: Account; edit?: 'profile' | 'preferences'; onBack: () => void }) {
  const t = useCopy();
  const router = useRouter();
  const { preferredLanguage, saveProfile, savePreferences, logout } = useApp();
  const initialProfile = account.profile;
  const initialPreferences = account.preferences;
  const initialType = BUSINESS_TYPES.find((option) => option.value === initialProfile?.business_category);
  const [stage, setStage] = useState(() => edit ?? (initialProfile ? (initialPreferences ? 'home' : 'preferences') : 'profile'));
  const [owner, setOwner] = useState(initialProfile?.owner_name ?? account.user.owner_name);
  const [shop, setShop] = useState(initialProfile?.shop_name ?? '');
  const [location, setLocation] = useState(initialProfile?.location ?? '');
  const [type, setType] = useState(initialType?.value ?? (initialProfile ? OTHER : null));
  const [custom, setCustom] = useState(initialType ? '' : initialProfile?.business_category ?? '');
  const [language, setLanguage] = useState<LanguageCode>(edit ? (initialProfile?.preferred_language ?? preferredLanguage) : preferredLanguage);
  const [opens, setOpens] = useState(initialPreferences?.opens_at ?? '');
  const [closes, setCloses] = useState(initialPreferences?.closes_at ?? '');
  const [collaboration, setCollaboration] = useState(initialPreferences?.neighbourhood_collaboration ?? false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<CopyKey | null>(null);
  const locked = useRef(false);
  const category = type === OTHER ? custom.trim() : type ?? '';

  if (stage === 'home') return <Redirect href="/(tabs)" />;

  async function run(action: () => Promise<void>, fallback: CopyKey) {
    if (locked.current) return;
    locked.current = true;
    setError(null);
    setBusy(true);
    try { await action(); }
    catch (cause) { setError(cause instanceof ApiError && cause.status === 401 ? 'auth.required' : fallback); }
    finally { locked.current = false; setBusy(false); }
  }

  function next() {
    if (stage === 'profile') {
      if ([owner.trim(), shop.trim(), location.trim(), category].some((value) => value.length < 2)) {
        setError('profile.required');
        return;
      }
      void run(async () => {
        await saveProfile({ owner_name: owner.trim(), shop_name: shop.trim(), location: location.trim(), business_category: category, preferred_language: language });
        if (edit) onBack();
        else setStage('preferences');
      }, 'error.profile');
      return;
    }
    if ([opens.trim(), closes.trim()].some((value) => value && !clock.test(value))) {
      setError('prefs.clock');
      return;
    }
    void run(async () => {
      await savePreferences({
        preferred_language: language, opens_at: opens.trim() || null, closes_at: closes.trim() || null,
        neighbourhood_collaboration: collaboration,
      });
      if (edit) onBack();
      else setStage('ready');
    }, 'prefs.error');
  }

  function back() {
    setError(null);
    if (stage === 'preferences' && !edit) setStage('profile');
    else onBack();
  }

  if (stage === 'ready' && account.profile && account.preferences) {
    const key = shopCategoryKey(account.profile.business_category);
    return (
      <OnboardingPage step={3} title={t('onboard.ready')}>
        <View style={[ui.card, styles.confirmation]}>
          <Icon name="checkmark-circle" size={52} />
          <Text style={[Typography.screen, ui.ink]}>{account.profile.shop_name}</Text>
          <Text style={[Typography.body, ui.ink]}>{key ? t(key) : account.profile.business_category}</Text>
          <Text style={[Typography.body, ui.ink]}>{getLanguageOption(account.preferences.preferred_language).nativeName}</Text>
          <Image source={shopIllustration} style={styles.confirmationImage} contentFit="contain" accessible={false} />
        </View>
        <PrimaryButton label={t('onboard.open')} icon="storefront-outline" onPress={() => router.replace('/(tabs)')} />
      </OnboardingPage>
    );
  }

  const inProfile = stage === 'profile';
  const languageInput = (
    <SelectInput label={t('profile.language')} options={languages} value={language}
      onChange={(value) => setLanguage(getLanguageOption(value).code)} disabled={busy}
      placeholder={t('onboard.choose')} closeLabel={t('common.close')} />
  );

  return (
    <OnboardingPage step={inProfile ? 2 : 3} editing={!!edit} title={t(inProfile ? (edit ? 'profile.edit' : 'profile.title') : 'prefs.title')}
      description={t(inProfile ? 'onboard.detailsHint' : 'prefs.hint')} onBack={busy ? undefined : back}>
      {inProfile ? (
        <>
          <View style={ui.card}>
            <TextInput label={t('profile.owner')} value={owner} onChangeText={setOwner} maxLength={100} editable={!busy} />
            <TextInput label={t('profile.shopName')} placeholder={t('onboard.shopExample')} value={shop} onChangeText={setShop} maxLength={120} editable={!busy} />
            <TextInput label={t('profile.location')} placeholder={t('onboard.locationExample')} value={location} onChangeText={setLocation} maxLength={120} editable={!busy} />
            {languageInput}
          </View>
          <Text role="heading" style={[Typography.card, ui.ink]}>{t('profile.category')}</Text>
          <View style={styles.categories} accessibilityRole="radiogroup" accessibilityLabel={t('profile.category')}>
            {BUSINESS_TYPES.map((option) => (
              <Pressable key={option.value} accessibilityRole="radio" accessibilityLabel={t(option.key)}
                aria-checked={type === option.value} disabled={busy} onPress={() => setType(option.value)}
                style={({ pressed }) => [styles.category, { backgroundColor: option.color }, type === option.value && styles.selected, pressed && ui.pressed]}>
                <View style={styles.categoryIcons}>
                  <Icon name={option.icon} />
                  {type === option.value && <Icon name="checkmark-circle" />}
                </View>
                <Text style={[Typography.button, ui.ink]}>{t(option.key)}</Text>
              </Pressable>
            ))}
          </View>
          {type === OTHER && <TextInput label={t('profile.customCategory')} value={custom} onChangeText={setCustom} maxLength={80} editable={!busy} />}
        </>
      ) : (
        <View style={ui.card}>
          {languageInput}
          <TextInput label={t('prefs.open')} value={opens} onChangeText={setOpens} placeholder="09:00" maxLength={5} editable={!busy} />
          <TextInput label={t('prefs.close')} value={closes} onChangeText={setCloses} placeholder="21:00" maxLength={5} editable={!busy} />
          <Text style={[Typography.caption, ui.muted]}>{t('prefs.clock')}</Text>
          <Pressable style={styles.switchRow} accessibilityRole="checkbox" aria-checked={collaboration}
            accessibilityLabel={t('prefs.collaboration')} disabled={busy} onPress={() => setCollaboration(!collaboration)}>
            <Icon name={collaboration ? 'checkbox-outline' : 'square-outline'} />
            <Text style={[Typography.button, ui.copy, ui.ink]}>{t('prefs.collaboration')}</Text>
          </Pressable>
          <Text style={[Typography.caption, ui.muted]}>{t('prefs.collaborationHint')}</Text>
        </View>
      )}
      {error && <FormError message={t(error)} />}
      <PrimaryButton label={t(inProfile ? (edit ? 'profile.save' : 'common.continue') : 'prefs.save')} loading={busy} onPress={next} icon="checkmark-outline" />
      {!edit && <SecondaryButton label={t('auth.logout')} disabled={busy} onPress={() => void run(async () => { await logout(); router.replace('/welcome'); }, 'auth.logoutError')} />}
    </OnboardingPage>
  );
}

export default function SetupScreen() {
  const router = useRouter();
  const { account, initializing, canEnterWorkspace, publicDemo } = useApp();
  const { mode, edit } = useLocalSearchParams<{ mode?: string; edit?: string }>();
  const t = useCopy();
  const back = () => router.canGoBack() ? router.back() : router.replace(edit && canEnterWorkspace ? '/settings' : '/welcome');

  if (initializing) return <OnboardingPage step={1} title={t('common.loading')}>{null}</OnboardingPage>;
  if (publicDemo) return <Redirect href="/welcome" />;
  if (!account && edit) return <Redirect href="/setup?mode=login" />;
  if (!account) return <AccountForm key={mode ?? 'register'} login={mode === 'login'} onBack={back} />;
  const editStage = account.preferences && (edit === 'profile' || edit === 'preferences') ? edit : undefined;
  return <BusinessForm key={account.user.id} account={account} edit={editStage} onBack={back} />;
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: Colors.background },
  content: { padding: Spacing.md, paddingBottom: Spacing.xl, gap: Spacing.md },
  progress: { flexDirection: 'row', gap: Spacing.sm },
  progressItem: { flex: 1, minWidth: 0, gap: Spacing.xs },
  progressBar: { height: 5, borderRadius: Radius.pill, backgroundColor: Colors.border },
  progressActive: { backgroundColor: BrandColors.marketGreen },
  green: { color: Colors.primary },
  error: { color: Colors.error.text, backgroundColor: Colors.error.surface, padding: Spacing.sm, borderRadius: Radius.sm },
  categories: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.sm },
  category: { flexBasis: '46%', flexGrow: 1, minWidth: 120, minHeight: 76, gap: Spacing.xs, borderWidth: 2, borderColor: 'transparent', borderRadius: Radius.md, padding: Spacing.sm },
  categoryIcons: { flexDirection: 'row', justifyContent: 'space-between' },
  selected: { borderColor: Colors.primary },
  switchRow: { minHeight: Touch.min, flexDirection: 'row', alignItems: 'center', gap: Spacing.sm },
  confirmation: { backgroundColor: BrandColors.freshGreen },
  confirmationImage: { width: '100%', height: 120 },
});
