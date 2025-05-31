"use client"

import { Button } from "@/components/ui/button"
import { Github } from "lucide-react"
import { useState } from "react"
import { useSession } from "@/providers/session-provider"
interface GitHubSSOButtonProps {
  onSuccess?: () => void
  onError?: (error: string) => void
}

export default function GitHubSSOButton({ onSuccess, onError }: GitHubSSOButtonProps) {
  const [isLoading, setIsLoading] = useState(false)
  const session = useSession()

  const handleGitHubSSO = async () => {
    setIsLoading(true)
    
    try {
      // First, check if we already have access to repositories
      const repoResponse = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.access_token}`,
        },
      })

      if (repoResponse.ok) {
        const repoData = await repoResponse.json()
        if (repoData.repositories && repoData.repositories.length > 0) {
          // We already have access, redirect to projects page
          window.location.href = '/en/github/projects'
          return
        }
      }

      // If we don't have access, get the GitHub App installation URL
      const response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/install-url`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.access_token}`,
        },
      })

      if (!response.ok) {
        throw new Error('Failed to get GitHub App installation URL')
      }

      const { installUrl } = await response.json()
      
      // Store the current URL to redirect back after installation
      localStorage.setItem('github_sso_redirect', '/en/github/projects')
      
      // Redirect to GitHub App installation
      window.location.href = installUrl
      
    } catch (error) {
      console.error('GitHub SSO error:', error)
      onError?.(error instanceof Error ? error.message : 'Failed to initiate GitHub SSO')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <Button 
      onClick={handleGitHubSSO}
      disabled={isLoading}
      className="w-full"
      variant="outline"
    >
      <Github className="mr-2 h-4 w-4" />
      {isLoading ? 'Connecting...' : 'Connect with GitHub SSO'}
    </Button>
  )
} 