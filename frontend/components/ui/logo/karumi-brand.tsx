import karumi from '@/public/logotype.svg'
import Image from 'next/image'

export const KarumiLogo = () => (<Image src={karumi} alt="Karumi Logo" className="h-10 w-10" />)

export const KarumiBrand = ({ className }: { className?: string }) => (
  <div className={`flex items-center gap-3 ${className || ''}`}>
    <KarumiLogo />
    <span className="text-3xl font-semibold tracking-tight">Karumi</span>
  </div>
)