import { Container } from '@/components/ui-old/container'
import { Section } from '@/components/ui-old/section'

interface Step {
  number: number
  title: string
  isHighlighted?: boolean
}

function ProcessStep({ number, title, isHighlighted }: Step) {
  return (
    <div className="relative w-full flex-1">
      {isHighlighted && (
        <div className="absolute -inset-4">
          <div
            className="mx-auto h-full w-full rotate-180 opacity-20 blur-lg filter"
            style={{
              background:
                'linear-gradient(90deg, #44ff9a -0.55%, #44b0ff 22.86%, #8b44ff 48.36%, #ff6644 73.33%, #ebff70 99.34%)',
            }}
          />
        </div>
      )}
      <div
        className={`relative overflow-hidden rounded-2xl border border-gray-200 bg-white`}
      >
        <div className="px-9 py-8">
          <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-gray-900 text-base font-bold text-white">
            {number}
          </div>
          <p className="mt-5 text-xl font-medium text-gray-900">{title}</p>
        </div>
      </div>
    </div>
  )
}

export function ProcessSteps() {
  return (
    <Section className="bg-gray-50">
      <Container>
        <div className="text-center">
          <h2 className="text-3xl font-bold text-gray-900 sm:text-4xl xl:text-5xl">
            How it works
          </h2>
          <p className="mx-auto mt-5 max-w-md text-base text-gray-600">
            With lots of unique blocks, you can easily build a page without
            coding. Build your next landing page.
          </p>
        </div>

        <div className="mx-auto mt-8 flex max-w-md flex-col items-center lg:mt-20 lg:max-w-none lg:flex-row">
          <ProcessStep
            number={1}
            title="Sign up for creating your first online store with ease."
          />

          <div className="hidden lg:-mx-2 lg:block">
            <svg
              className="h-4 w-auto text-gray-300"
              viewBox="0 0 81 16"
              fill="none"
              stroke="currentColor"
            >
              <line
                y1="-0.5"
                x2="18.0278"
                y2="-0.5"
                transform="matrix(-0.5547 0.83205 0.83205 0.5547 11 1)"
              />
              <line
                y1="-0.5"
                x2="18.0278"
                y2="-0.5"
                transform="matrix(-0.5547 0.83205 0.83205 0.5547 46 1)"
              />
              <line
                y1="-0.5"
                x2="18.0278"
                y2="-0.5"
                transform="matrix(-0.5547 0.83205 0.83205 0.5547 81 1)"
              />
            </svg>
          </div>

          <ProcessStep
            number={2}
            title="Add your products to your store and customize."
            isHighlighted
          />

          <div className="hidden lg:-mx-2 lg:block">
            <svg
              className="h-4 w-auto text-gray-300"
              viewBox="0 0 81 16"
              fill="none"
              stroke="currentColor"
            >
              <line
                y1="-0.5"
                x2="18.0278"
                y2="-0.5"
                transform="matrix(-0.5547 0.83205 0.83205 0.5547 11 1)"
              />
              <line
                y1="-0.5"
                x2="18.0278"
                y2="-0.5"
                transform="matrix(-0.5547 0.83205 0.83205 0.5547 46 1)"
              />
              <line
                y1="-0.5"
                x2="18.0278"
                y2="-0.5"
                transform="matrix(-0.5547 0.83205 0.83205 0.5547 81 1)"
              />
            </svg>
          </div>

          <ProcessStep
            number={3}
            title="Sell and earn as much as you can. Grow fast."
          />
        </div>
      </Container>
    </Section>
  )
}
