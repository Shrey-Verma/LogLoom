import { Container } from '../../ui-old/container'
import { Section } from '../../ui-old/section'
import Image from 'next/image'

export function TrustedBrands() {
  const brands = [
    {
      name: 'Vertex',
      logo: 'https://cdn.rareblocks.xyz/collection/clarity/images/brands/1/logo-vertex.svg',
    },
    {
      name: 'Squarestone',
      logo: 'https://cdn.rareblocks.xyz/collection/clarity/images/brands/1/logo-squarestone.svg',
    },
    {
      name: 'Martino',
      logo: 'https://cdn.rareblocks.xyz/collection/clarity/images/brands/1/logo-martino.svg',
    },
    {
      name: 'Waverio',
      logo: 'https://cdn.rareblocks.xyz/collection/clarity/images/brands/1/logo-waverio.svg',
    },
  ]

  return (
    <Section className="bg-white">
      <Container>
        <div className="xl:flex xl:items-center xl:justify-between">
          <h2 className="text-center text-xl font-bold text-gray-400 xl:text-left">
            1000+ Big brands trust us
          </h2>

          <div className="mt-10 grid grid-cols-1 items-center gap-y-6 sm:grid-cols-2 sm:gap-y-8 lg:grid-cols-4 lg:gap-x-8 xl:mt-0">
            {brands.map((brand) => (
              <Image
                key={brand.name}
                className="mx-auto h-9 w-auto object-contain"
                src={brand.logo}
                alt={brand.name}
                width={100}
                height={36}
              />
            ))}
          </div>
        </div>
      </Container>
    </Section>
  )
}
