import { Container } from '../../ui-old/container'
import { Section } from '../../ui-old/section'
import { HeroForm } from './hero-form'
import { HeroStats } from './hero-stats'

export function Hero() {
  return (
    <Section className="pb-12 pt-12 sm:pb-16 lg:pt-8">
      <Container>
        <div className="mx-auto grid max-w-lg grid-cols-1 gap-y-12 lg:max-w-full lg:grid-cols-2 lg:items-center lg:gap-x-16">
          <div>
            <div className="text-center lg:text-left">
              <h1 className="text-4xl font-bold leading-tight text-gray-900 sm:text-5xl sm:leading-tight lg:text-6xl lg:leading-tight">
                A special credit card made for Developers.
              </h1>
              <p className="mt-2 text-lg text-gray-600 sm:mt-8">
                Lorem ipsum dolor sit amet, consectetur adipiscing elit.
                Vehicula massa in enim luctus. Rutrum arcu.
              </p>

              <HeroForm />
            </div>

            <HeroStats />
          </div>

          <div>
            <img
              className="w-full"
              src="https://d33wubrfki0l68.cloudfront.net/d6f1462500f7670e0db6b76b35054a081679a5a0/0ce15/images/hero/5.1/illustration.png"
              alt="Hero illustration"
            />
          </div>
        </div>
      </Container>
    </Section>
  )
}
