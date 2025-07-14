import { Stats } from '@/components/marketing/Stats'
import { TrustedBrands } from '@/components/sections/brands/trusted-brands'
import { CtaForm } from '@/components/sections/cta/cta-form'
import { FeaturesGrid } from '@/components/sections/features/features-grid'
import { TaskFeature } from '@/components/sections/features/task-feature'
import { VideoHero } from '@/components/sections/hero/video-hero'
import { ProcessSteps } from '@/components/sections/how-it-works/process-steps'
import { IntegrationLogos } from '@/components/sections/integrations/integration-logos'
import { PlatformFeatures } from '@/components/sections/platform/platform-features'
import { getDictionary } from '@/get-dictionary'
import { Locale } from '@/i18n-config'

export default async function Home(props: {
  params: Promise<{ lang: Locale }>;
}) {
  const { lang } = await props.params;  
  const dictionary = await getDictionary(lang);
  console.log('Dictionary', dictionary)

  return (
    <div className="min-h-screen bg-gray-50">
      <VideoHero />
      <TrustedBrands />
      <ProcessSteps />
      <TaskFeature />
      <PlatformFeatures />
      <FeaturesGrid />
      <IntegrationLogos />
      <CtaForm />
      <Stats />
    </div>
  )
}
