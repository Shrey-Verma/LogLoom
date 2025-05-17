import { FooterAlt } from '../../../components/layout/footer-alt'
import { Header } from '../../../components/layout/header'

export default function MarketingLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <div className="flex min-h-screen flex-col bg-gray-50">
      <Header />

      <main className="flex-1">{children}</main>

      <FooterAlt />
    </div>
  )
}
