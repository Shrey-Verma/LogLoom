"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Github, GitPullRequest, Lock, Unlock, ExternalLink, ArrowRight } from "lucide-react"
import { useRouter, useSearchParams } from "next/navigation"
import { useSession } from "@/providers/session-provider"

interface Repository {
  id: string
  name: string
  full_name: string
  description: string | null
  private: boolean
  html_url: string
  default_branch: string
  stats?: {
    total_prs: number
    open_prs: number
    has_prs: boolean
    error?: string
  }
}

interface RepositoriesResponse {
  repositories: Repository[]
  total_count: number
}

export default function ProjectSelectionPage() {
  const [repositories, setRepositories] = useState<Repository[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const session = useSession()
  const router = useRouter()
  const searchParams = useSearchParams()

  useEffect(() => {
    // Check for installation_id from URL parameters (after GitHub App setup)
    const installationId = searchParams.get('installation_id')
    console.log('installationId', installationId)
    
    if (installationId) {
      // Store the installation ID for future use
      localStorage.setItem('github_app_installation_id', installationId)
      
      // Clean the URL by removing the installation_id parameter
      const newUrl = window.location.pathname
      window.history.replaceState({}, '', newUrl)
    }
    
    fetchRepositories()
  }, [searchParams])

  const fetchRepositories = async () => {
    try {
      setLoading(true)
      
      // Try to get repositories from the default installation first      
      let response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories`, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.access_token}`,
        },
      })
      
      // If that fails, try with a specific installation ID if we have one
      if (!response.ok) {
        const installationId = localStorage.getItem('github_app_installation_id')
        if (installationId) {
          response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/installation/${installationId}/repositories`, {
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${session?.access_token}`,
            },
          })
        }
      }
      
      if (!response.ok) {
        // If both requests fail, redirect to GitHub setup
        console.log('No GitHub access detected, redirecting to setup...')
        router.push('/en/github')
        return
      }

      const data: RepositoriesResponse = await response.json()
      
      // Check if we actually have repositories
      if (!data.repositories || data.repositories.length === 0) {
        console.log('No repositories accessible, redirecting to GitHub setup...')
        router.push('/en/github')
        return
      }
      
      setRepositories(data.repositories)
    } catch (err) {
      // Network error or other issues - redirect to GitHub setup
      console.log('Error fetching repositories, redirecting to GitHub setup...')
      router.push('/en/github')
    } finally {
      setLoading(false)
    }
  }

  const handleSelectProject = (repository: Repository) => {
    // Navigate to project dashboard or PR list
    const [owner, repo] = repository.full_name.split('/')
    router.push(`/en/github/projects/${owner}/${repo}`)
  }

  const handleViewOnGitHub = (url: string) => {
    window.open(url, '_blank')
  }

  if (loading) {
    return (
      <div className="container mx-auto p-6">
        <div className="mb-8">
          <h1 className="text-3xl font-bold mb-2">Select a Project</h1>
          <p className="text-gray-600">Choose a repository to analyze pull requests</p>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[...Array(6)].map((_, i) => (
            <Card key={i} className="h-48">
              <CardHeader>
                <Skeleton className="h-6 w-3/4" />
                <Skeleton className="h-4 w-full" />
              </CardHeader>
              <CardContent>
                <Skeleton className="h-4 w-1/2 mb-2" />
                <Skeleton className="h-4 w-1/3" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="container mx-auto p-6">
        <Card className="max-w-md mx-auto">
          <CardHeader>
            <CardTitle className="text-red-600">Error</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-600 mb-4">{error}</p>
            <Button onClick={fetchRepositories} variant="outline">
              Try Again
            </Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="container mx-auto p-6">
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2 flex items-center gap-2">
          <Github className="h-8 w-8" />
          Select a Project
        </h1>
        <p className="text-gray-600">
          Choose from {repositories.length} accessible repositories to analyze pull requests
        </p>
      </div>

      {repositories.length === 0 ? (
        <Card className="max-w-md mx-auto">
          <CardHeader>
            <CardTitle>No Repositories Found</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-600 mb-4">
              No repositories are accessible through your GitHub App installation.
            </p>
            <Button onClick={() => router.push('/en/github')} variant="outline">
              Back to GitHub Setup
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {repositories.map((repo) => (
            <Card 
              key={repo.full_name} 
              className="hover:shadow-lg transition-shadow cursor-pointer group"
              onClick={() => handleSelectProject(repo)}
            >
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <CardTitle className="text-lg flex items-center gap-2 group-hover:text-blue-600 transition-colors">
                      {repo.private ? (
                        <Lock className="h-4 w-4 text-gray-500" />
                      ) : (
                        <Unlock className="h-4 w-4 text-gray-500" />
                      )}
                      {repo.name}
                    </CardTitle>
                    <CardDescription className="text-sm text-gray-500 mt-1">
                      {repo.full_name}
                    </CardDescription>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={(e) => {
                      e.stopPropagation()
                      handleViewOnGitHub(repo.html_url)
                    }}
                    className="opacity-0 group-hover:opacity-100 transition-opacity"
                  >
                    <ExternalLink className="h-4 w-4" />
                  </Button>
                </div>
              </CardHeader>
              
              <CardContent className="pt-0">
                <p className="text-sm text-gray-600 mb-4 line-clamp-2">
                  {repo.description || "No description available"}
                </p>
                
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <GitPullRequest className="h-4 w-4 text-gray-500" />
                    <span className="text-sm font-medium">
                      {repo.stats?.total_prs || 0} PRs
                    </span>
                    {(repo.stats?.open_prs || 0) > 0 && (
                      <Badge variant="secondary" className="text-xs">
                        {repo.stats?.open_prs} open
                      </Badge>
                    )}
                  </div>
                  
                  <Badge variant={repo.private ? "secondary" : "outline"}>
                    {repo.private ? "Private" : "Public"}
                  </Badge>
                </div>

                {repo.stats?.error && (
                  <div className="text-xs text-red-500 mb-2">
                    Error loading PR stats
                  </div>
                )}

                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">
                    Default: {repo.default_branch}
                  </span>
                  
                  <div className="flex items-center gap-1 text-blue-600 group-hover:text-blue-700 transition-colors">
                    <span className="text-sm font-medium">Analyze</span>
                    <ArrowRight className="h-4 w-4" />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <div className="mt-8 text-center">
        <Button 
          variant="outline" 
          onClick={() => router.push('/en/github')}
        >
          Back to GitHub Setup
        </Button>
      </div>
    </div>
  )
} 