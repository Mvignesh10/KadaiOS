import type { Href } from 'expo-router';
import type { CopyKey } from '@/locales';
import type { FeatureKey } from '@/theme/features';

export const dashboardTools = [
  { feature: 'billing', title: 'tool.bills', description: 'tool.billsDescription', href: '/(tabs)/billing' },
  { feature: 'inventory', title: 'tool.stock', description: 'tool.stockDescription', href: '/(tabs)/inventory' },
  { feature: 'cashFlow', title: 'tool.money', description: 'tool.moneyDescription', href: '/money' },
  { feature: 'stockout', title: 'feature.stockWarnings', description: 'tool.warningsDescription', href: '/stock-warnings' },
  { feature: 'neighbourhood', title: 'feature.nearbyShops', description: 'tool.nearbyDescription' },
  { feature: 'expiryRescue', title: 'feature.saveProducts', description: 'tool.rescueDescription', href: '/rescue' },
  { feature: 'bulkPurchasing', title: 'feature.buyTogether', description: 'tool.bulkDescription' },
  { feature: 'intelligence', title: 'feature.smartTips', description: 'tool.tipsDescription', href: '/smart-tips' },
] as const satisfies readonly { feature: FeatureKey; title: CopyKey; description: CopyKey; href?: string }[];

export function toolDestination(tool: (typeof dashboardTools)[number]): Href {
  return 'href' in tool ? tool.href : { pathname: '/tool/[feature]', params: { feature: tool.feature } };
}
