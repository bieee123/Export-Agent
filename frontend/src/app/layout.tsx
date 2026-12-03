import type { Metadata } from "next";

import "flag-icons/css/flag-icons.min.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "Export Buyer Agent",
  description: "Agent untuk menemukan buyer ekspor dan menyusun outreach yang aman.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="id">
      <body>{children}</body>
    </html>
  );
}
