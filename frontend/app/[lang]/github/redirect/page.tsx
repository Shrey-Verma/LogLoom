"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Loader2, CheckCircle } from "lucide-react"

export default function GitHubRedirectPage() {
  const router = useRouter()

  useEffect(() => {
    const handleRedirect = async () => {
      try {
        // Small delay to ensure GitHub App installation is complete
        await new Promise(resolve => setTimeout(resolve, 2000))
        
        // Check if we now have access to repositories
        const response = await fetch('http://localhost:8000/github/app/repositories')
        
        if (response.ok) {
          const data = await response.json()
          if (data.repositories && data.repositories.length > 0) {
            // Success! Redirect to projects page
            router.push('/en/github/projects')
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
  }, [router])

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