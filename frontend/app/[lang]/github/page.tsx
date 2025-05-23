import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Github } from "lucide-react"
import GitHubConnectButton from "@/components/github/github-connect-button"
import GitHubConnectionStatus from "@/components/github/github-connection-status"


export default function GitHubIntegrationPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-xl">Connect to GitHub</CardTitle>
          <CardDescription>Link your GitHub account to import repositories and enable collaboration</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="rounded-lg border border-dashed border-gray-200 p-6 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-gray-100">
              <Github className="h-6 w-6 text-gray-600" />
            </div>
            <h3 className="mt-3 text-sm font-medium">GitHub Integration</h3>
            <p className="mt-2 text-xs text-muted-foreground">
              We&apos;ll use GitHub to sync your repositories and manage your projects. This integration requires read access
              to your repositories.
            </p>
          </div>

          <div className="rounded-lg bg-gray-50 p-4">
            <h4 className="text-sm font-medium">What permissions do we need?</h4>
            <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Read access to your repositories</span>
              </li>
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Webhook access to receive repository events</span>
              </li>
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Organization access (if applicable)</span>
              </li>
            </ul>
          </div>
          <GitHubConnectionStatus />
      </CardContent>
      <CardFooter>
        <GitHubConnectButton />
      </CardFooter>
    </Card>
    </div>
  )
}


