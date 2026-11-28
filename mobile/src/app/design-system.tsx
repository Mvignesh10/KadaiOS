import { Redirect } from 'expo-router';

const Preview = __DEV__
  // eslint-disable-next-line @typescript-eslint/no-require-imports -- Metro removes the gallery and its assets from release builds.
  ? (require('@/components/DesignSystemPreview') as typeof import('@/components/DesignSystemPreview')).DesignSystemPreview
  : null;

export default function DesignSystemRoute() {
  return Preview ? <Preview /> : <Redirect href="/" />;
}
