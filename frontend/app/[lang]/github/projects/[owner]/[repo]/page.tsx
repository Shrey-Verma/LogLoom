"use client"

import { useState, useEffect } from "react"
import { useParams, useRouter } from "next/navigation"
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { 
  Github, 
  GitPullRequest, 
  MessageSquare, 
  Plus, 
  Minus, 
  Calendar,
  ExternalLink,
  ArrowLeft,
  Lock,
  Unlock,
  TrendingUp,
  Brain
} from "lucide-react"
import { useSession } from "@/providers/session-provider"

interface PullRequest {
  number: number
  title: string
  state: string
  created_at: string
  updated_at: string
  merged_at: string | null
  author: string
  html_url: string
  comments: number
  additions: number
  deletions: number
  changed_files: number
}

interface Repository {
  name: string
  full_name: string
  description: string | null
  private: boolean
  html_url: string
  clone_url: string
  default_branch: string
}

interface Statistics {
  total_prs: number
  open_prs: number
  closed_prs: number
  merged_prs: number
  recent_prs_30_days: number
  total_comments: number
  total_additions: number
  total_deletions: number
}

interface AISummary {
  status: string
  ai_summary: string
  model: string
  timestamp: string
  error?: string
}

interface ProjectDetails {
  repository: Repository
  statistics: Statistics
  recent_prs: PullRequest[]
  ai_summary?: AISummary
}

export default function ProjectDetailPage() {
  const params = useParams()
  const router = useRouter()
  const [projectData, setProjectData] = useState<ProjectDetails | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [aiSummaryLoading, setAiSummaryLoading] = useState(false)
  const session = useSession()

  const owner = params.owner as string
  const repo = params.repo as string

  useEffect(() => {
    if (owner && repo) {
      fetchProjectDetails()
    }
  }, [owner, repo])

  const fetchProjectDetails = async () => {
    try {
      setLoading(true)
      
      // Get installation_id from localStorage if available
      const installationId = localStorage.getItem('github_app_installation_id')
      
      let response;
      
      // Try the general endpoint first with installation_id as query param      
      if (installationId) {        
        const urlWithQuery = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${owner}/${repo}/details?installation_id=${installationId}`
        response = await fetch(urlWithQuery, {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        })
        
        // If that fails, try the installation-specific endpoint
        if (!response.ok) {
          const urlWithPath = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/installation/${installationId}/repositories/${owner}/${repo}/details`
          response = await fetch(urlWithPath, {
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${session?.access_token}`,
            },
          })
        }
      } else {
        // If no installation_id, try the general endpoint without query param
        response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${owner}/${repo}/details`, {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        })
      }

      
      if (!response.ok) {
        if (response.status === 401 || response.status === 403) {
          // Unauthorized or forbidden - redirect to GitHub setup
          console.log('No GitHub access detected, redirecting to setup...')
          router.push('/en/github')
          return
        }
        throw new Error('Failed to fetch project details')
      }

      const data: ProjectDetails = await response.json()
      setProjectData(data)
    } catch (err) {
      // Check if it's a network error or authentication issue
      if (err instanceof Error && err.message.includes('fetch')) {
        console.log('Network error, redirecting to GitHub setup...')
        router.push('/en/github')
        return
      }
      setError(err instanceof Error ? err.message : 'Failed to load project details')
    } finally {
      setLoading(false)
    }
  }

  const fetchAISummary = async () => {
    if (!projectData) return;
    
    try {
      setAiSummaryLoading(true)
      
      // Prepare data for AI summary
      const summaryData = {
        repository: projectData.repository,
        statistics: projectData.statistics,
        recent_prs_count: projectData.recent_prs.length,
        recent_prs_sample: projectData.recent_prs.slice(0, 3).map(pr => ({
          title: pr.title,
          state: pr.state,
          author: pr.author,
          created_at: pr.created_at,
          merged_at: pr.merged_at,
          comments: pr.comments,
          additions: pr.additions,
          deletions: pr.deletions
        }))
      }
      
      const response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/ai-summary`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.access_token}`,
        },
        body: JSON.stringify(summaryData)
      })
      
      if (!response.ok) {
        throw new Error('Failed to generate AI summary')
      }
      
      const aiSummary: AISummary = await response.json()
      setProjectData(prev => prev ? { ...prev, ai_summary: aiSummary } : null)
    } catch (err) {
      console.error('Error generating AI summary:', err)
      const errorSummary: AISummary = {
        status: 'error',
        ai_summary: '',
        model: '',
        timestamp: new Date().toISOString(),
        error: err instanceof Error ? err.message : 'Failed to generate AI summary'
      }
      setProjectData(prev => prev ? { ...prev, ai_summary: errorSummary } : null)
    } finally {
      setAiSummaryLoading(false)
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    })
  }

  const getStateColor = (state: string, merged_at: string | null) => {
    if (merged_at) return "bg-purple-100 text-purple-800"
    if (state === "open") return "bg-green-100 text-green-800"
    return "bg-gray-100 text-gray-800"
  }

  const getStateIcon = (state: string, merged_at: string | null) => {
    if (merged_at) return "🟣"
    if (state === "open") return "🟢"
    return "🔴"
  }

  if (loading) {
    return (
      <div className="container mx-auto p-6">
        <div className="mb-6">
          <Skeleton className="h-8 w-64 mb-2" />
          <Skeleton className="h-4 w-96" />
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          {[...Array(4)].map((_, i) => (
            <Card key={i}>
              <CardContent className="p-6">
                <Skeleton className="h-8 w-16 mb-2" />
                <Skeleton className="h-4 w-20" />
              </CardContent>
            </Card>
          ))}
        </div>
        
        <Card>
          <CardHeader>
            <Skeleton className="h-6 w-32" />
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="border-b pb-4">
                  <Skeleton className="h-5 w-3/4 mb-2" />
                  <Skeleton className="h-4 w-1/2" />
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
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
            <div className="flex gap-2">
              <Button onClick={fetchProjectDetails} variant="outline">
                Try Again
              </Button>
              <Button onClick={() => router.push('/en/github/projects')} variant="ghost">
                Back to Projects
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  if (!projectData) {
    return null
  }

  const { repository, statistics, recent_prs } = projectData

  return (
    <div className="container mx-auto p-6">
      {/* Header */}
      <div className="mb-8">
        <Button 
          variant="ghost" 
          onClick={() => router.push('/en/github/projects')}
          className="mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Projects
        </Button>
        
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2 flex items-center gap-2">
              {repository.private ? (
                <Lock className="h-8 w-8 text-gray-500" />
              ) : (
                <Unlock className="h-8 w-8 text-gray-500" />
              )}
              {repository.name}
            </h1>
            <p className="text-gray-600 mb-2">{repository.full_name}</p>
            {repository.description && (
              <p className="text-gray-700 mb-4">{repository.description}</p>
            )}
            <div className="flex items-center gap-4">
              <Badge variant={repository.private ? "secondary" : "outline"}>
                {repository.private ? "Private" : "Public"}
              </Badge>
              <span className="text-sm text-gray-500">
                Default branch: {repository.default_branch}
              </span>
            </div>
          </div>
          
          <Button 
            variant="outline"
            onClick={() => window.open(repository.html_url, '_blank')}
          >
            <ExternalLink className="h-4 w-4 mr-2" />
            View on GitHub
          </Button>
        </div>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-blue-600">{statistics.total_prs}</p>
                <p className="text-sm text-gray-600">Total PRs</p>
              </div>
              <GitPullRequest className="h-8 w-8 text-blue-500" />
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-green-600">{statistics.open_prs}</p>
                <p className="text-sm text-gray-600">Open PRs</p>
              </div>
              <div className="h-8 w-8 bg-green-100 rounded-full flex items-center justify-center">
                <span className="text-green-600 font-bold">O</span>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-purple-600">{statistics.merged_prs}</p>
                <p className="text-sm text-gray-600">Merged PRs</p>
              </div>
              <div className="h-8 w-8 bg-purple-100 rounded-full flex items-center justify-center">
                <span className="text-purple-600 font-bold">M</span>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-orange-600">{statistics.recent_prs_30_days}</p>
                <p className="text-sm text-gray-600">Last 30 days</p>
              </div>
              <TrendingUp className="h-8 w-8 text-orange-500" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Activity Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3">
              <MessageSquare className="h-6 w-6 text-blue-500" />
              <div>
                <p className="text-xl font-semibold">{statistics.total_comments}</p>
                <p className="text-sm text-gray-600">Total Comments</p>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3">
              <Plus className="h-6 w-6 text-green-500" />
              <div>
                <p className="text-xl font-semibold text-green-600">+{statistics.total_additions}</p>
                <p className="text-sm text-gray-600">Lines Added</p>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3">
              <Minus className="h-6 w-6 text-red-500" />
              <div>
                <p className="text-xl font-semibold text-red-600">-{statistics.total_deletions}</p>
                <p className="text-sm text-gray-600">Lines Deleted</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* AI Summary Card */}
      {projectData && (
        <Card className="mb-8">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-purple-600" />
                <CardTitle>AI Project Insights</CardTitle>
              </div>
              {!projectData.ai_summary && (
                <Button 
                  onClick={fetchAISummary}
                  disabled={aiSummaryLoading}
                  variant="outline"
                  size="sm"
                >
                  {aiSummaryLoading ? 'Generating...' : 'Generate AI Summary'}
                </Button>
              )}
            </div>
            <CardDescription>
              AI-powered analysis of your repository activity and patterns
            </CardDescription>
          </CardHeader>
          <CardContent>
            {projectData.ai_summary ? (
              <div>
                {projectData.ai_summary.status === 'success' ? (
                  <div className="space-y-4">
                    <div className="prose prose-lg max-w-none prose-headings:text-gray-900 prose-headings:font-semibold prose-h1:text-2xl prose-h1:mb-6 prose-h1:mt-8 prose-h2:text-xl prose-h2:mb-4 prose-h2:mt-6 prose-h3:text-lg prose-h3:mb-3 prose-h3:mt-4 prose-p:text-gray-700 prose-p:leading-relaxed prose-p:mb-4 prose-strong:text-gray-900 prose-strong:font-semibold prose-ul:my-4 prose-li:my-2 prose-li:text-gray-700">
                      <ReactMarkdown 
                        remarkPlugins={[remarkGfm]}
                        components={{
                          h1: ({children}) => <h1 className="text-2xl font-semibold text-gray-900 mb-6 mt-8 first:mt-0">{children}</h1>,
                          h2: ({children}) => <h2 className="text-xl font-semibold text-gray-900 mb-4 mt-6 first:mt-0">{children}</h2>,
                          h3: ({children}) => <h3 className="text-lg font-semibold text-gray-900 mb-3 mt-4 first:mt-0">{children}</h3>,
                          p: ({children}) => <p className="text-gray-700 leading-relaxed mb-4 last:mb-0">{children}</p>,
                          ul: ({children}) => <ul className="list-disc list-inside space-y-2 my-4 text-gray-700">{children}</ul>,
                          ol: ({children}) => <ol className="list-decimal list-inside space-y-2 my-4 text-gray-700">{children}</ol>,
                          li: ({children}) => <li className="text-gray-700 leading-relaxed">{children}</li>,
                          strong: ({children}) => <strong className="font-semibold text-gray-900">{children}</strong>,
                          em: ({children}) => <em className="italic text-gray-800">{children}</em>,
                          code: ({children}) => <code className="bg-gray-100 text-gray-800 px-2 py-1 rounded text-sm font-mono">{children}</code>,
                          pre: ({children}) => <pre className="bg-gray-100 p-4 rounded-lg overflow-x-auto my-4">{children}</pre>,
                        }}
                      >
                        {projectData.ai_summary.ai_summary}
                      </ReactMarkdown>
                    </div>
                    <div className="flex items-center justify-between text-xs text-gray-500 border-t pt-3">
                      <span>Generated by {projectData.ai_summary.model}</span>
                      <span>
                        {new Date(projectData.ai_summary.timestamp).toLocaleDateString('en-US', {
                          year: 'numeric',
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit'
                        })}
                      </span>
                    </div>
                  </div>
                ) : (
                  <div className="text-red-600 bg-red-50 p-4 rounded-lg">
                    <p className="font-medium">Failed to generate AI summary</p>
                    <p className="text-sm mt-1">{projectData.ai_summary.error}</p>
                    <Button 
                      onClick={fetchAISummary}
                      disabled={aiSummaryLoading}
                      variant="outline"
                      size="sm"
                      className="mt-2"
                    >
                      Try Again
                    </Button>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-8">
                <Brain className="h-12 w-12 text-gray-300 mx-auto mb-4" />
                <p className="text-gray-500 mb-4">
                  Get AI-powered insights about your repository's activity, patterns, and development trends.
                </p>
                <Button 
                  onClick={fetchAISummary}
                  disabled={aiSummaryLoading}
                  className="bg-purple-600 hover:bg-purple-700"
                >
                  {aiSummaryLoading ? 'Generating AI Summary...' : 'Generate AI Summary'}
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Recent Pull Requests */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <GitPullRequest className="h-5 w-5" />
            Recent Pull Requests
          </CardTitle>
          <CardDescription>
            Latest {recent_prs.length} pull requests from this repository
          </CardDescription>
        </CardHeader>
        <CardContent>
          {recent_prs.length === 0 ? (
            <div className="text-center py-8">
              <GitPullRequest className="h-12 w-12 text-gray-300 mx-auto mb-4" />
              <p className="text-gray-500">No pull requests found</p>
            </div>
          ) : (
            <div className="space-y-4">
              {recent_prs.map((pr) => (
                <div 
                  key={pr.number} 
                  className="border rounded-lg p-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-lg">{getStateIcon(pr.state, pr.merged_at)}</span>
                        <h3 className="font-semibold text-lg">#{pr.number} {pr.title}</h3>
                        <Badge className={getStateColor(pr.state, pr.merged_at)}>
                          {pr.merged_at ? 'Merged' : pr.state}
                        </Badge>
                      </div>
                      <p className="text-sm text-gray-600">
                        by {pr.author} • Created {formatDate(pr.created_at)}
                        {pr.merged_at && ` • Merged ${formatDate(pr.merged_at)}`}
                      </p>
                    </div>
                    
                    <Button 
                      variant="ghost" 
                      size="sm"
                      onClick={() => window.open(pr.html_url, '_blank')}
                    >
                      <ExternalLink className="h-4 w-4" />
                    </Button>
                  </div>
                  
                  <div className="flex items-center gap-6 text-sm text-gray-600">
                    <div className="flex items-center gap-1">
                      <MessageSquare className="h-4 w-4" />
                      {pr.comments} comments
                    </div>
                    <div className="flex items-center gap-1">
                      <Plus className="h-4 w-4 text-green-600" />
                      {pr.additions}
                    </div>
                    <div className="flex items-center gap-1">
                      <Minus className="h-4 w-4 text-red-600" />
                      {pr.deletions}
                    </div>
                    <div className="flex items-center gap-1">
                      <span>{pr.changed_files} files changed</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
} 