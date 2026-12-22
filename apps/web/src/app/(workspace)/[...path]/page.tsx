import { screens } from "@/lib/routes";
import { View } from "@/components/view";
export const dynamicParams = false;
export function generateStaticParams() {
  return Object.keys(screens).flatMap((k) => [
    { path: [k] },
    { path: ["demo", k] },
  ]);
}
export default function Page() {
  return <View />;
}
