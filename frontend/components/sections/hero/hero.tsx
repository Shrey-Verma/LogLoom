import { Container } from "@/components/ui-old/container"
import { Section } from "@/components/ui-old/section"
import { HeroForm } from "./hero-form"
import { HeroStats } from "./hero-stats"
import Image from "next/image"

export function Hero() {
  return (
    <Section className="py-32 lg:py-40">
      <Container>
        <div className="grid items-center gap-8 lg:grid-cols-2">
          <div className="flex flex-col items-center text-center lg:items-start lg:text-left">
            <h1 className="my-6 text-pretty text-4xl font-bold lg:text-6xl">
              Streamline Your Development Workflow
            </h1>
            <p className="mb-8 max-w-xl text-muted-foreground lg:text-xl">
              Connect your tools, automate your processes, and focus on what matters most - building great software.
            </p>

            <div className="w-full">
              <HeroForm />
            </div>

            <HeroStats />
          </div>

          <div>
            <Image
              className="w-full"
              src="https://d33wubrfki0l68.cloudfront.net/d6f1462500f7670e0db6b76b35054a081679a5a0/0ce15/images/hero/5.1/illustration.png"
              alt="Hero illustration"
              width={600}
              height={400}
              priority
            />
          </div>
        </div>
      </Container>
    </Section>
  )
}
