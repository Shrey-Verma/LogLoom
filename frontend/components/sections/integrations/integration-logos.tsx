import { Container } from '../../ui-old/container'
import { Section } from '../../ui-old/section'
import Image from 'next/image'

export function IntegrationLogos() {
  return (
    <Section className="bg-white">
      <Container>
        <div className="grid grid-cols-1 items-center gap-8 md:grid-cols-3">
          <div>
            <Image
              className="w-full md:hidden"
              src="https://cdn.rareblocks.xyz/collection/clarity/images/integrations/3/top-logos.png"
              alt="Top logos"
              width={400}
              height={200}
            />
            <Image
              className="hidden w-full md:block lg:translate-y-12"
              src="https://cdn.rareblocks.xyz/collection/clarity/images/integrations/3/left-logos.png"
              alt="Left logos"
              width={400}
              height={600}
            />
          </div>

          <div className="text-center">
            <h2 className="text-3xl font-bold text-gray-900 sm:text-4xl xl:text-5xl">
              Connect with 250+ Apps
            </h2>
            <p className="mt-6 text-lg font-normal text-gray-600">
              With lots of unique blocks, you can easily build a page without
              coding. Build your next landing page.
            </p>
          </div>

          <div>
            <Image
              className="w-full md:hidden"
              src="https://cdn.rareblocks.xyz/collection/clarity/images/integrations/3/bottom-logos.png"
              alt="Bottom logos"
              width={400}
              height={200}
            />
            <Image
              className="hidden w-full md:block lg:translate-y-12"
              src="https://cdn.rareblocks.xyz/collection/clarity/images/integrations/3/right-logos.png"
              alt="Right logos"
              width={400}
              height={600}
            />
          </div>
        </div>
      </Container>
    </Section>
  )
}
