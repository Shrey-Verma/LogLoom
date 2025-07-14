import { Button } from '../ui-old/button'
import Image from 'next/image'

export function Stats() {
  return (
    <section className="bg-gray-50 py-10 sm:py-16 lg:py-24">
      <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
        <div className="grid items-center gap-y-10 md:grid-cols-2 md:gap-x-20">
          <div className="relative pl-16 pr-10 sm:pl-6 md:order-2 md:pl-0 xl:pr-0">
            <Image
              className="absolute -right-4 top-6 xl:-right-12"
              src="https://cdn.rareblocks.xyz/collection/celebration/images/features/3/dots-pattern.svg"
              alt="Dots pattern"
              width={100}
              height={100}
            />

            <div className="relative ml-auto max-w-xs">
              <div className="aspect-w-3 aspect-h-4 overflow-hidden">
                <Image
                  className="h-full w-full scale-150 object-cover"
                  src="https://cdn.rareblocks.xyz/collection/celebration/images/features/3/man-woman-discussing.jpg"
                  alt="Man and woman discussing"
                  width={400}
                  height={533}
                />
              </div>

              <div className="absolute -left-16 bottom-0">
                <div className="bg-yellow-300">
                  <div className="py-4 pl-4 pr-10 sm:py-6 sm:pl-8 sm:pr-16">
                    <svg
                      className="h-9 w-9 sm:h-14 sm:w-14"
                      xmlns="http://www.w3.org/2000/svg"
                      fill="#FFF"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth="1"
                        d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
                      />
                    </svg>
                    <span className="mt-3 block text-xl font-bold text-black sm:mt-6 sm:text-4xl lg:text-5xl">
                      2,984
                    </span>
                    <span className="mt-2 block text-sm font-medium leading-snug text-amber-900 sm:text-base">
                      Customer chat
                      <br />
                      served on July
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="md:order-1">
            <h2 className="text-3xl font-bold leading-tight text-black sm:text-4xl lg:text-5xl">
              Grow business with Celebration.
            </h2>
            <p className="mt-4 text-base leading-relaxed text-gray-600">
              Amet minim mollit non deserunt ullamco est sit aliqua dolor do
              amet sint. Velit officia consequat duis enim velit mollit.
              Exercitation veniam consequat sunt nostrud amet.
            </p>

            <Button className="mt-8 inline-flex items-center justify-center rounded-md bg-blue-600 px-8 py-3 text-base font-semibold text-white transition-all duration-200 hover:bg-blue-700 focus:bg-blue-700">
              Start exploring
            </Button>
          </div>
        </div>
      </div>
    </section>
  )
}
