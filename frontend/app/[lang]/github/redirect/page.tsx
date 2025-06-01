"use client"

import { useEffect } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Loader2, CheckCircle } from "lucide-react"
import { useSession } from "@/providers/session-provider"

export default function GitHubRedirectPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const session = useSession()
  
  useEffect(() => {
    const handleRedirect = async () => {
      try {
        // Small delay to ensure GitHub App installation is complete
        await new Promise(resolve => setTimeout(resolve, 2000))
        
        // Check for installation_id from URL parameters
        const installationId = searchParams.get('installation_id')
        
        let response;
        if (installationId) {
          // If we have an installation_id, use it directly          
          response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/installation/${installationId}/repositories`, {
            headers: {
              'Authorization': `Bearer ${session?.access_token}`,
            },
          })
        } else {
          // Otherwise try the default endpoint          
          response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories`, {
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${session?.access_token}`,
            },
          })
        
        }
        
        if (response.ok) {
          const data = await response.json()
          if (data.repositories && data.repositories.length > 0) {
            // Success! Pass installation_id to projects page if available
            const projectsUrl = installationId 
              ? `/en/github/projects?installation_id=${installationId}`
              : '/en/github/projects'
            router.push(projectsUrl)
            return
          }
        }
        
        // If no repositories found, redirect back to GitHub setup page
        router.push('/en/github')
        
      } catch (error) {
        console.error('Error checking GitHub access:', error)
        // On error, redirect back to GitHub setup page
        router.push('/en/github')
      }
    }

    handleRedirect()
  }, [router, searchParams, session?.access_token])

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-xl flex items-center gap-2">
            <Loader2 className="h-5 w-5 animate-spin" />
            Setting up GitHub Connection
          </CardTitle>
        </CardHeader>
        <CardContent className="text-center">
          <div className="space-y-4">
            <CheckCircle className="h-12 w-12 text-green-500 mx-auto" />
            <div>
              <p className="text-sm text-gray-600 mb-2">
                GitHub App installation successful!
              </p>
              <p className="text-xs text-gray-500">
                Redirecting to project selection...
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
} 