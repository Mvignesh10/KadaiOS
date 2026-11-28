import { Redirect, Tabs } from 'expo-router';
import { StyleSheet } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { LoadingState } from '@/components/ui/feedback';
import { BottomNavigation, type Destination } from '@/components/ui/navigation';
import { useApp } from '@/context/AppContext';
import { useCopy } from '@/locales';
import { Colors } from '@/theme/tokens';

const tabs = [
  { route: 'index', destination: 'home', label: 'nav.home' },
  { route: 'billing', destination: 'bills', label: 'nav.bills' },
  { route: 'speak', destination: 'speak', label: 'nav.speak' },
  { route: 'inventory', destination: 'stock', label: 'nav.stock' },
  { route: 'more', destination: 'more', label: 'nav.more' },
] as const;

export default function TabsLayout() {
  const t = useCopy();
  const { initializing, canEnterWorkspace } = useApp();

  if (initializing) return <LoadingState label={t('common.loading')} />;
  if (!canEnterWorkspace) return <Redirect href="/" />;

  return (
    <Tabs backBehavior="history" screenOptions={{ headerShown: false }}
      tabBar={({ state, emitter, navigateToTab }) => {
        const current = state.routes[state.index];
        const selected = tabs.find(({ route }) => route === current.name)?.destination ?? 'home';
        const select = (destination: Destination) => {
          const name = tabs.find((tab) => tab.destination === destination)?.route;
          const route = state.routes.find((tab) => tab.name === name);
          if (!route) return;
          const event = emitter.emit({ type: 'tabPress', target: route.key, canPreventDefault: true });
          if (route.key !== current.key && !event.defaultPrevented) navigateToTab(route.key);
        };
        return (
          <SafeAreaView edges={['left', 'right', 'bottom']} style={styles.bar}>
            <BottomNavigation selected={selected} onSelect={select} label={t('nav.main')}
              labels={Object.fromEntries(tabs.map(({ destination, label }) => [destination, t(label)]))} />
          </SafeAreaView>
        );
      }}>
      {tabs.map(({ route, label }) => <Tabs.Screen key={route} name={route} options={{ title: t(label) }} />)}
    </Tabs>
  );
}

const styles = StyleSheet.create({
  bar: { backgroundColor: Colors.surface },
});
