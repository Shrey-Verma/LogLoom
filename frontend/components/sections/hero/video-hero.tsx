'use client'

import { useState } from 'react'
import { Button } from '../../ui-old/button'
import { Container } from '../../ui-old/container'
import Image from 'next/image'

export function VideoHero() {
  const [showVideo, setShowVideo] = useState(false)

  return (
    <section className="bg-gray-50 pt-12 sm:pt-16">
      <Container>
        <div className="mx-auto max-w-2xl text-center">
          {/*<h1 className="px-6 text-lg text-gray-600">
            Smart email campaign builder, made for Developers
          </h1>*/}
          <p className="mt-5 text-4xl font-bold leading-tight text-gray-900 sm:text-5xl sm:leading-tight lg:text-6xl lg:leading-tight">
            AI-Powered Support That Works
            <span className="relative inline-flex sm:inline">
              <span className="absolute inset-0 h-full w-full bg-gradient-to-r from-[#44BCFF] via-[#FF44EC] to-[#FF675E] opacity-30 blur-lg filter" />
              <span className="relative"> for You </span>
            </span>
          </p>

          <p className="mt-5 text-lg text-gray-600">
            Automate guest inquiries, streamline bookings, and reduce staff
            costs with a fully AI-driven support system.
          </p>

          <div className="mt-9 px-8 sm:flex sm:items-center sm:justify-center sm:space-x-5 sm:px-0">
            <Button size="lg" className="w-full sm:w-auto">
              Get more customers
            </Button>

            <Button
              variant="outline"
              size="lg"
              className="mt-4 w-full sm:mt-0 sm:w-auto"
              onClick={() => setShowVideo(true)}
            >
              <svg
                className="mr-2 h-5 w-5"
                viewBox="0 0 18 18"
                fill="none"
                stroke="currentColor"
              >
                <path
                  d="M8.18003 13.4261C6.8586 14.3918 5 13.448 5 11.8113V5.43865C5 3.80198 6.8586 2.85821 8.18003 3.82387L12.5403 7.01022C13.6336 7.80916 13.6336 9.44084 12.5403 10.2398L8.18003 13.4261Z"
                  strokeWidth="2"
                  strokeMiterlimit="10"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              Watch free demo
            </Button>
          </div>

          {/*<p className="mt-8 text-base text-gray-500">
            60 Days free trial · No credit card required
          </p>*/}
        </div>
      </Container>

      {showVideo && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-75">
          <div className="relative mx-4 w-full max-w-4xl">
            <button
              className="absolute right-0 top-0 -translate-y-full translate-x-full transform p-4 text-white"
              onClick={() => setShowVideo(false)}
            >
              <svg
                className="h-6 w-6"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
            <div className="relative pt-[56.25%]">
              <iframe
                className="absolute inset-0 h-full w-full"
                src="https://www.youtube.com/embed/your-video-id?autoplay=1"
                allow="autoplay; encrypted-media"
                allowFullScreen
              />
            </div>
          </div>
        </div>
      )}

      <div className="bg-white pb-12">
        <div className="relative">
          <div className="absolute inset-0 h-2/3 bg-gray-50" />
          <div className="relative mx-auto">
            <div className="lg:mx-auto lg:max-w-6xl">
              <Image
                className="scale-110 transform"
                src="https://cdn.rareblocks.xyz/collection/clarity/images/hero/2/illustration.png"
                alt="Hero illustration"
                width={1200}
                height={800}
              />
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
