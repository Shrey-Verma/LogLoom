import { ReactNode } from 'react'

interface FeatureCardProps {
  icon: ReactNode
  title: string
  description: string
  className?: string
}

export function FeatureCard({
  icon,
  title,
  description,
  className,
}: FeatureCardProps) {
  return (
    <div className={className}>
      <div className="mx-auto">{icon}</div>
      <h3 className="mt-12 text-xl font-bold text-gray-900">{title}</h3>
      <p className="mt-5 text-base text-gray-600">{description}</p>
    </div>
  )
}
