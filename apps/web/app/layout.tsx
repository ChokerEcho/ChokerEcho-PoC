import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'ChokerEcho',
  description: 'Silent Sensor Data Monitor',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="ja">
      <body>{children}</body>
    </html>
  )
}
