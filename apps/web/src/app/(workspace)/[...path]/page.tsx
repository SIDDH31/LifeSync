import { screens } from "@/lib/routes";
import { View } from "@/components/view";
export const dynamicParams = false;
export function generateStaticParams() {
  return [
    { path: ["demo"] },
    { path: ["demo", "today"] },
    ...Object.keys(screens).flatMap((k) => [
      { path: [k] },
      { path: ["demo", k] },
    ]),
  ];
}
export default function Page() {
  return <View />;
}
