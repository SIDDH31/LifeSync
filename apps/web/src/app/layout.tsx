import "@fontsource-variable/inter/index.css";
import "@fontsource/instrument-serif/latin-400.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import "./globals.css";
import "./workspace.css";
import "./planify.css";
import "./journal.css";
import type { Metadata } from "next";
export const metadata: Metadata = {
  title: "LifeSync · Personal planner",
  description: "Plan your day, track habits and protect your focus time.",
  icons: { icon: "/mark.svg" },
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `try{document.documentElement.dataset.theme=localStorage.getItem('appearance')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}catch{}
const appearance=matchMedia('(prefers-color-scheme: dark)');appearance.addEventListener('change',()=>{try{if(!localStorage.getItem('appearance'))document.documentElement.dataset.theme=appearance.matches?'dark':'light'}catch{}})`,
          }}
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
