import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "ChokerEcho",
  description: "Silent Sensor Data Monitor",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body>
        <nav className="fixed top-4 left-4 z-50 flex gap-2">
          <Link
            href="/"
            className="px-4 py-2 bg-white/10 hover:bg-white/20 backdrop-blur rounded-lg text-white text-sm font-medium transition-all border border-white/10"
          >
            📊 ダッシュボード
          </Link>
        </nav>
        {children}
      </body>
    </html>
  );
}
