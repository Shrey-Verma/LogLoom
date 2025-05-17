import { Container } from '../../ui-old/container'
import { Section } from '../../ui-old/section'
import { FeatureCard } from './feature-card'

const features = [
  {
    icon: (
      <svg
        className="mx-auto"
        width="46"
        height="46"
        viewBox="0 0 46 46"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <path
          d="M45 29V23C45 10.85 35.15 1 23 1C10.85 1 1 10.85 1 23V29"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M13 29H1V41C1 43.209 2.791 45 5 45H13V29Z"
          fill="#D4D4D8"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M45 29H33V45H41C43.209 45 45 43.209 45 41V29Z"
          fill="#D4D4D8"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
    title: 'Support',
    description:
      'Lorem ipsum dolor sit amet, consectetur adipis elit. Sit enim nec, proin faucibus nibh et sagittis a.',
  },
  {
    icon: (
      <svg
        className="mx-auto"
        width="46"
        height="46"
        viewBox="0 0 46 46"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <path
          d="M27 27H19V45H27V27Z"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M9 37H1V45H9V37Z"
          fill="#D4D4D8"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M45 17H37V45H45V17Z"
          fill="#D4D4D8"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M5 17L15 7L23 15L37 1"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M28 1H37V10"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
    title: 'Sales',
    description:
      'Lorem ipsum dolor sit amet, consectetur adipis elit. Sit enim nec, proin faucibus nibh et sagittis a.',
  },
  {
    icon: (
      <svg
        className="mx-auto"
        width="42"
        height="42"
        viewBox="0 0 42 42"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <path
          d="M41 1H1V41H41V1Z"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M18 7H7V20H18V7Z"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M18 26H7V35H18V26Z"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M35 7H24V35H35V7Z"
          fill="#D4D4D8"
          stroke="#161616"
          strokeWidth="2"
          strokeMiterlimit="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    ),
    title: 'Onboarding',
    description:
      'Lorem ipsum dolor sit amet, consectetur adipis elit. Sit enim nec, proin faucibus nibh et sagittis a.',
  },
]

export function FeaturesGrid() {
  return (
    <Section className="bg-white">
      <Container>
        <div className="text-center">
          <h2 className="text-3xl font-bold leading-tight text-gray-900 sm:text-4xl xl:text-5xl">
            Make every step user-centric
          </h2>
          <p className="mt-4 text-base leading-7 text-gray-600 sm:mt-8">
            Lorem ipsum dolor sit amet, consectetur adipis elit
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-y-12 text-center sm:mt-16 sm:grid-cols-2 sm:gap-x-12 md:grid-cols-3 md:gap-0 xl:mt-24">
          {features.map((feature, index) => (
            <FeatureCard
              key={index}
              {...feature}
              className="md:border-l md:border-gray-200 md:p-8 lg:p-14"
            />
          ))}
        </div>
      </Container>
    </Section>
  )
}
