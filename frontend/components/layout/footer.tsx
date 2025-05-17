import Link from 'next/link'
import { Container } from '@/components/ui-old/container'
import { BonsolBrand } from '@/components/ui/logo/bonsol-brand'

export function Footer() {
  return (
    <footer className="bg-gray-900 py-12 sm:py-16">
      <Container>
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
          <div className="flex-shrink-0">
            <Link href="/" className="flex">
              <BonsolBrand />
            </Link>
            <p className="mt-6 text-base font-normal text-gray-300">
              Clarity gives you the blocks and components you need to create a
              truly professional website.
            </p>
          </div>

          <div className="lg:col-span-2">
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
              <div>
                <p className="text-lg font-semibold text-white">Company</p>
                <ul className="mt-6 space-y-5">
                  <li>
                    <a
                      href="#"
                      className="text-base font-normal text-gray-300 transition-all duration-200 hover:text-white"
                    >
                      About
                    </a>
                  </li>
                  <li>
                    <a
                      href="#"
                      className="text-base font-normal text-gray-300 transition-all duration-200 hover:text-white"
                    >
                      Features
                    </a>
                  </li>
                  <li>
                    <a
                      href="#"
                      className="text-base font-normal text-gray-300 transition-all duration-200 hover:text-white"
                    >
                      Works
                    </a>
                  </li>
                  <li>
                    <a
                      href="#"
                      className="text-base font-normal text-gray-300 transition-all duration-200 hover:text-white"
                    >
                      Support
                    </a>
                  </li>
                </ul>
              </div>

              <div>
                <p className="text-lg font-semibold text-white">Help</p>
                <ul className="mt-6 space-y-4">
                  <li>
                    <a
                      href="#"
                      className="text-base font-normal text-gray-300 transition-all duration-200 hover:text-white"
                    >
                      Customer Support
                    </a>
                  </li>
                  <li>
                    <a
                      href="#"
                      className="text-base font-normal text-gray-300 transition-all duration-200 hover:text-white"
                    >
                      Terms & Conditions
                    </a>
                  </li>
                  <li>
                    <a
                      href="#"
                      className="text-base font-normal text-gray-300 transition-all duration-200 hover:text-white"
                    >
                      Privacy Policy
                    </a>
                  </li>
                </ul>
              </div>
            </div>

            <div className="mt-12 md:mt-20">
              <div className="lg:flex lg:items-center lg:justify-between">
                <ul className="flex items-center space-x-3 md:order-2">
                  <li>
                    <a
                      href="#"
                      className="text-lg font-medium text-white transition-all duration-200 hover:text-gray-300"
                    >
                      Features
                    </a>
                  </li>
                  <li>
                    <a
                      href="#"
                      className="text-lg font-medium text-white transition-all duration-200 hover:text-gray-300"
                    >
                      Works
                    </a>
                  </li>
                  <li>
                    <a
                      href="#"
                      className="text-lg font-medium text-white transition-all duration-200 hover:text-gray-300"
                    >
                      Support
                    </a>
                  </li>
                </ul>

                <p className="mt-8 text-lg font-normal text-white lg:mt-0">
                  © Copyright 2024, All Rights Reserved
                </p>
              </div>
            </div>
          </div>
        </div>
      </Container>
    </footer>
  )
}
