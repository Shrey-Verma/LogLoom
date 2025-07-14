import { Button } from '../../ui-old/button'
import { Container } from '../../ui-old/container'
import { Section } from '../../ui-old/section'
import Image from 'next/image'

export function TaskFeature() {
  return (
    <Section className="bg-white">
      <Container>
        <div className="grid grid-cols-1 gap-y-8 md:grid-cols-2 md:items-center md:gap-x-16">
          <div className="text-center md:text-left lg:pr-16">
            <h2 className="text-3xl font-bold text-gray-900 sm:text-4xl xl:text-5xl">
              Never miss any task
            </h2>
            <p className="mt-4 text-base text-gray-700 sm:mt-8">
              Lorem ipsum dolor sit amet, consectetur adipis elit. Sit enim nec,
              proin faucibus nibh et sagittis a. Lacinia purus ac amet
              pellentesque aliquam enim.
            </p>

            <div className="group relative mt-10 inline-flex">
              <div className="transitiona-all absolute -inset-px rounded-xl bg-gradient-to-r from-[#44BCFF] via-[#FF44EC] to-[#FF675E] opacity-70 blur-lg filter duration-1000 group-hover:-inset-1 group-hover:opacity-100 group-hover:duration-200" />
              <Button size="lg" className="relative">
                Add First Task
              </Button>
            </div>
          </div>

          <div>
            <Image
              className="mx-auto w-full"
              src="https://cdn.rareblocks.xyz/collection/clarity/images/features/2/illustration.png"
              alt="Task management illustration"
              width={600}
              height={400}
            />
          </div>
        </div>
      </Container>
    </Section>
  )
}
