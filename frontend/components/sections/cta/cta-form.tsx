import { Button } from '../../ui-old/button'
import { Container } from '../../ui-old/container'
import { Input } from '../../ui-old/input'
import { Section } from '../../ui-old/section'
import { TestimonialCard } from '../testimonials/testimonial-card'

export function CtaForm() {
  return (
    <Section className="bg-gray-900">
      <Container>
        <div className="grid grid-cols-1 items-center gap-10 sm:gap-16 lg:grid-cols-2">
          <TestimonialCard
            quote="You made it so simple. My new site is so much faster and easier to work with than my old site. I just choose the page, make the change."
            author={{
              name: 'Jerome Bell',
              role: 'CTO',
              company: 'Waverio',
              image:
                'https://cdn.rareblocks.xyz/collection/clarity/images/cta/3/avatar-female.png',
            }}
          />

          <div className="mx-auto max-w-md text-center lg:max-w-none lg:text-left">
            <h2 className="text-3xl font-bold text-white sm:text-4xl xl:text-5xl">
              Get a demo 💪 Build landing pages.
            </h2>
            <p className="mt-8 text-base font-normal leading-7 text-gray-300">
              Create custom landing pages with Rareblocks that converts more
              visitors than any website.
            </p>

            <form className="mt-16">
              <label className="text-lg font-bold text-white">
                Provide email address to get free demo
              </label>
              <div className="relative mx-auto mt-5 max-w-lg lg:mx-0">
                <div className="absolute -inset-2">
                  <div
                    className="mx-auto h-full w-full rotate-180 opacity-30 blur-lg filter"
                    style={{
                      background:
                        'linear-gradient(90deg, #44ff9a -0.55%, #44b0ff 22.86%, #8b44ff 48.36%, #ff6644 73.33%, #ebff70 99.34%)',
                    }}
                  />
                </div>

                <div className="relative">
                  <Input
                    type="email"
                    placeholder="Enter your email address"
                    className="block w-full border-white bg-gray-900 px-5 py-6 text-white placeholder-gray-400 focus:border-white"
                  />
                  <div className="mt-4 sm:absolute sm:inset-y-0 sm:right-0 sm:mt-0 sm:flex sm:items-center sm:pr-3">
                    <Button variant="secondary" className="w-full sm:w-auto">
                      Get started now
                    </Button>
                  </div>
                </div>
              </div>
            </form>
          </div>
        </div>
      </Container>
    </Section>
  )
}
