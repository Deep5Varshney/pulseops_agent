import type { Metadata } from "next";
// @ts-ignore Next.js processes this stylesheet at build time.
import "./globals.css";

export const metadata: Metadata = {
  title: "PulseOps Agent",
  description: "Incident Triage & Rollback Execution Agent",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-gray-50 text-gray-900 antialiased">{children}</body>
    </html>
  );
}