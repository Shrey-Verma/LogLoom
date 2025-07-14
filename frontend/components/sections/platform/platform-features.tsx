import { Container } from '../../ui-old/container'
import { Section } from '../../ui-old/section'
import Image from 'next/image'

interface PlatformFeatureProps {
  image: string
  title: string
  description: string
}

function PlatformFeature({ image, title, description }: PlatformFeatureProps) {
  return (
    <div className="flex flex-col justify-between">
      <div className="relative mx-8 flex-shrink-0 md:mx-0">
        <div className="absolute -inset-1">
          <div
            className="mx-auto h-full w-full rotate-180 opacity-20 blur-lg filter"
            style={{
              background:
                'linear-gradient(90deg, #44ff9a -0.55%, #44b0ff 22.86%, #8b44ff 48.36%, #ff6644 73.33%, #ebff70 99.34%)',
            }}
          />
        </div>
        <Image
          className="relative mx-auto h-auto w-full drop-shadow-lg filter"
          src={image}
          alt={title}
          width={300}
          height={200}
        />
      </div>

      <div className="mt-6 md:mt-10">
        <h3 className="text-xl font-bold text-gray-900">{title}</h3>
        <p className="mt-4 text-base font-normal leading-7 text-gray-600">
          {description}
        </p>
      </div>
    </div>
  )
}

export function PlatformFeatures() {
  const features = [
    {
      image:
        'https://cdn.rareblocks.xyz/collection/clarity/images/how-it-works/2/illustration-1.png',
      title: 'Track Customers',
      description:
        'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Eleifend nullam cons.',
    },
    {
      image:
        'https://cdn.rareblocks.xyz/collection/clarity/images/how-it-works/2/illustration-2.png',
      title: 'Get Feedbacks',
      description:
        'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Eleifend nullam cons.',
    },
    {
      image:
        'https://cdn.rareblocks.xyz/collection/clarity/images/how-it-works/2/illustration-3.png',
      title: 'See Results',
      description:
        'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Eleifend nullam cons.',
    },
  ]

  return (
    <Section className="bg-white">
      <Container>
        <div className="mx-auto max-w-4xl px-4 text-center sm:px-0">
          <h2 className="text-3xl font-bold text-gray-900 sm:text-4xl xl:text-5xl">
            The only platform that creates unique & rare UI Kits with
            TailwindCSS
          </h2>
        </div>

        <div className="relative mx-auto mt-12 max-w-md md:mt-20 md:max-w-none">
          <div className="absolute inset-x-0 top-36 hidden xl:block">
            <Image
              className="mx-auto h-auto w-full max-w-xl object-contain"
              src="https://cdn.rareblocks.xyz/collection/clarity/images/how-it-works/2/line-pattern.png"
              alt="Line pattern"
              width={600}
              height={200}
            />
          </div>

          <div className="grid grid-cols-1 gap-y-12 text-center md:grid-cols-3 md:gap-x-16 md:text-left xl:gap-x-32">
            {features.map((feature, index) => (
              <PlatformFeature key={index} {...feature} />
            ))}
          </div>
        </div>
      </Container>
    </Section>
  )
}
