import { useRef, useState } from 'react';

import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';

import { SecondaryButton } from './ui/buttons';
import { StatusIndicator } from './ui/feedback';

export function SessionAction({ disabled = false }: { disabled?: boolean }) {
  const t = useCopy();
  const { account, logout, exitDemo } = useApp();
  const pending = useRef(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function endSession() {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setFailed(false);
    try {
      await (account ? logout() : exitDemo());
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
      pending.current = false;
    }
  }

  return (
    <>
      <SecondaryButton label={t(account ? 'auth.logout' : 'settings.exitDemo')} icon="log-out-outline"
        loading={busy} disabled={disabled} onPress={() => void endSession()} />
      {failed && <StatusIndicator label={t(account ? 'auth.logoutError' : 'settings.exitDemoError')} tone="error" announce />}
    </>
  );
}
