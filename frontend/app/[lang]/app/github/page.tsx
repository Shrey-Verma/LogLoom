"use client"

import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Github } from "lucide-react"
import GitHubConnectButton from "@/components/github/github-connect-button"
import GitHubConnectionStatus from "@/components/github/github-connection-status"
import GitHubSSOButton from "@/components/github/github-sso-button"
import { Separator } from "@/components/ui/separator"
import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { useSession } from "@/providers/session-provider"

export default function GitHubIntegrationPage() {
  const router = useRouter()
  const session = useSession()
  
  useEffect(() => {
    // Check if user already has access to repositories
    const checkExistingAccess = async () => {
      try {        
        
        const response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories`, {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        })
        
        if (response.ok) {
          const data = await response.json()
          if (data.repositories && data.repositories.length > 0) {
            // User already has access, redirect to projects page
            router.push('/en/app/repositories')
          }
        }
      } catch {
        // If there's an error, stay on this page to allow connection setup
        console.log('No existing GitHub connection found')
      }
    }

    checkExistingAccess()
  }, [router, session?.access_token])

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-xl">Connect to GitHub</CardTitle>
          <CardDescription>Link your GitHub account to import repositories and analyze pull requests</CardDescription>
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
          
          <div className="space-y-3">
            <div>
              <h3 className="text-sm font-medium mb-2">OAuth Connection</h3>
              <GitHubConnectButton />
            </div>
            
            <Separator />
            
            <div>
              <h3 className="text-sm font-medium mb-2">SSO Connection (Recommended)</h3>
              <GitHubSSOButton />
            </div>
          </div>
        </CardContent>
        <CardFooter className="flex items-center gap-2 text-sm text-gray-600">
          <Github className="h-4 w-4" />
          Choose your preferred connection method above
        </CardFooter>
      </Card>
    </div>
  )
}


