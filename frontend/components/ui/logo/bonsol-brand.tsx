
import bonsol from '@/public/bonsol.svg'
import Image from 'next/image'

export const BonsolLogo = () => (<Image src={bonsol} alt="Bonsol Logo" className="h-10 w-10" />)

export const BonsolBrand = ({ className }: { className?: string }) => (
  <div className={`flex items-center gap-3 ${className || ''}`}>
    <BonsolLogo />
    <span className="text-3xl font-semibold tracking-tight">Bonsol</span>
  </div>
)