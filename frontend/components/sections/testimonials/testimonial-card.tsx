import Image from 'next/image'

interface TestimonialCardProps {
  quote: string
  author: {
    name: string
    role: string
    company: string
    image: string
  }
  className?: string
}

export function TestimonialCard({
  quote,
  author,
  className,
}: TestimonialCardProps) {
  return (
    <div
      className={`mx-auto max-w-sm -rotate-3 rounded-2xl bg-white xl:max-w-md ${className}`}
    >
      <div className="p-6 sm:px-10 sm:py-12">
        <Image
          className="h-7 w-auto"
          src="https://cdn.rareblocks.xyz/collection/clarity/images/cta/3/crowny-logo.svg"
          alt="Company logo"
          width={100}
          height={28}
        />

        <blockquote className="mt-6">
          <p className="text-lg font-normal leading-relaxed text-gray-900">
            {quote}
          </p>
        </blockquote>

        <div className="mt-8 flex items-center justify-between">
          <div className="flex items-center">
            <Image
              className="h-11 w-11 flex-shrink-0 rounded-full object-cover"
              src={author.image}
              alt={author.name}
              width={44}
              height={44}
            />
            <div className="ml-3">
              <p className="text-lg font-bold text-gray-900">{author.name}</p>
              <p className="mt-0.5 text-base font-normal text-gray-600">
                {author.role}, {author.company}
              </p>
            </div>
          </div>

          <Image
            className="h-12 w-auto"
            src="https://cdn.rareblocks.xyz/collection/clarity/images/cta/3/signature.svg"
            alt="Signature"
            width={80}
            height={48}
          />
        </div>
      </div>
    </div>
  )
}
