import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Auth System", template: "%s · Auth System" },
  description: "Full stack authentication demo",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
