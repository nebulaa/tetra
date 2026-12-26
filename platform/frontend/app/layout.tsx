import type { Metadata } from "next";
import type { ReactNode } from "react";
import Header from "./components/Header";
import "./globals.css";
import { themeInitScript } from "./lib/theme-init";

export const metadata: Metadata = {
  title: { default: "Tetra · Agentic cybersecurity learning", template: "%s · Tetra" },
  description: "Agentic cybersecurity learning: check what you know, practise with an AI tutor, then prove it in a test.",
};

export const dynamic = "force-dynamic";

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body>
        <Header />
        <main className="mx-auto max-w-6xl px-5 py-8 pb-24">{children}</main>
      </body>
    </html>
  );
}
