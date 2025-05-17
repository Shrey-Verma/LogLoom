interface StatItemProps {
  number: string
  label: string
}

function StatItem({ number, label }: StatItemProps) {
  return (
    <div className="flex items-center">
      <p className="text-3xl font-medium text-gray-900 sm:text-4xl">{number}</p>
      <p className="ml-3 whitespace-pre-line text-sm text-gray-900">{label}</p>
    </div>
  )
}

export function HeroStats() {
  return (
    <div className="mt-10 flex items-center justify-center space-x-6 sm:space-x-8 lg:justify-start">
      <StatItem number="2943" label="Cards\nDelivered" />

      <div className="hidden sm:block">
        <svg
          className="text-gray-400"
          width="16"
          height="39"
          viewBox="0 0 16 39"
          fill="none"
          stroke="currentColor"
          xmlns="http://www.w3.org/2000/svg"
        >
          <line x1="0.72265" y1="10.584" x2="15.7226" y2="0.583975" />
          <line x1="0.72265" y1="17.584" x2="15.7226" y2="7.58398" />
          <line x1="0.72265" y1="24.584" x2="15.7226" y2="14.584" />
          <line x1="0.72265" y1="31.584" x2="15.7226" y2="21.584" />
          <line x1="0.72265" y1="38.584" x2="15.7226" y2="28.584" />
        </svg>
      </div>

      <StatItem number="$1M+" label="Transaction\nCompleted" />
    </div>
  )
}
