
import gebind from '@/public/gebind.svg'
import Image from 'next/image'

export const GebindLogo = () => (<Image src={gebind} alt="Gebind Logo" className="h-10 w-10" />)

export const GebindBrand = ({ className }: { className?: string }) => (
  <div className={`flex items-center gap-3 ${className || ''}`}>
    <GebindLogo />
    <span className="text-3xl font-semibold tracking-tight">Gebind</span>
  </div>
)