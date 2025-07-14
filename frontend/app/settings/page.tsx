import GitHubIntegrationCard from "@/components/github/github-integration-card"
import GitHubRepositoryList from "@/components/github/github-repository-list"
import GitHubSettingsPanel from "@/components/github/github-settings-panel"
import GitHubSuccessBanner from "@/components/github/github-success-banner"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Suspense } from "react"

export default function GitHubIntegrationPage() {
  return (
    <div className="container mx-auto py-10 space-y-8">
      <Suspense>
        <GitHubSuccessBanner />
      </Suspense>

      <h1 className="text-3xl font-bold">GitHub Integration</h1>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-1">
          <GitHubIntegrationCard />
        </div>

        <div className="md:col-span-2">
          <Tabs defaultValue="repositories">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="repositories">Repositories</TabsTrigger>
              <TabsTrigger value="settings">Settings</TabsTrigger>
            </TabsList>
            <TabsContent value="repositories" className="mt-4">
              <GitHubRepositoryList />
            </TabsContent>
            <TabsContent value="settings" className="mt-4">
              <GitHubSettingsPanel />
            </TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  )
}
