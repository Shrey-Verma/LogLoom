import { ReactNode } from 'react'
import { cn } from '../../lib/utils'

interface SectionProps {
  children: ReactNode
  className?: string
}

export function Section({ children, className }: SectionProps) {
  return (
    <section className={cn('py-12 sm:py-16 lg:py-20', className)}>
      {children}
    </section>
  )
}
