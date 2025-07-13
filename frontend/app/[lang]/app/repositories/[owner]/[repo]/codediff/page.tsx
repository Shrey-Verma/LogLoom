"use client"

import { useState, useEffect, useCallback } from "react"
import { useParams, useRouter } from "next/navigation"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { ArrowLeft, GitCommit, Plus, Minus, FileText, Loader2, AlertCircle } from "lucide-react"
import { useSession } from "@/providers/session-provider"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { useSupabaseClient } from "@/providers/session-provider"

interface FileDiff {
  filename: string
  status: string // added, modified, removed, renamed
  additions: number
  deletions: number
  changes: number
  patch: string
}

interface PullRequestDiff {
  number: number
  title: string
  author: string
  created_at: string
  files: FileDiff[]
  total_additions: number
  total_deletions: number
  total_changes: number
}

export default function CodeDiffPage() {
  const params = useParams()
  const router = useRouter()
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [diffs, setDiffs] = useState<PullRequestDiff[]>([])
  const [hasMore, setHasMore] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [currentEndDate, setCurrentEndDate] = useState<Date>(new Date())
  const session = useSession()
  const supabase = useSupabaseClient()

  const owner = params.owner as string
  const repo = params.repo as string

  const fetchDiffs = useCallback(async (endDate: Date, isLoadingMore = false) => {
    try {
      if (!session) {
        throw new Error('Not authenticated')
      }

      if (!supabase) {
        throw new Error('Supabase client not initialized')
      }

      if (!isLoadingMore) {
        setLoading(true)
      } else {
        setLoadingMore(true)
      }
      
      // Get 3 days of diffs
      const end = endDate.toISOString()
      const start = new Date(endDate.getTime() - 3 * 24 * 60 * 60 * 1000).toISOString()

      const { data: { session: currentSession }, error: sessionError } = await supabase.auth.getSession()
      if (sessionError || !currentSession) {
        throw new Error(sessionError?.message || 'Session expired')
      }

      const response = await fetch(
        `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${owner}/${repo}/prs/detailed?start_date=${start}&end_date=${end}`,
        {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${currentSession.access_token}`
          },
        }
      )

      if (!response.ok) {
        const errorText = await response.text()
        throw new Error(`Failed to fetch diffs: ${errorText}`)
      }

      const data = await response.json()
      
      if (data.pull_requests && data.pull_requests.length > 0) {
        // Sort PRs by most recent first
        const sortedPRs = data.pull_requests.sort((a: any, b: any) => {
          return new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
        })
        
        // If loading more, append to existing diffs
        if (isLoadingMore) {
          setDiffs(prev => [...prev, ...sortedPRs])
        } else {
          setDiffs(sortedPRs)
        }

        // Update hasMore based on whether we got any results
        setHasMore(sortedPRs.length > 0)
      } else {
        if (!isLoadingMore) {
          setDiffs([])
        }
        setHasMore(false)
      }
      setError(null)
    } catch (err) {
      console.error('Error fetching diffs:', err)
      setError(err instanceof Error ? err.message : 'Failed to fetch diffs')
      if (!isLoadingMore) {
        setDiffs([])
      }
      setHasMore(false)
    } finally {
      if (isLoadingMore) {
        setLoadingMore(false)
      } else {
        setLoading(false)
      }
    }
  }, [owner, repo, session, supabase])

  useEffect(() => {
    fetchDiffs(new Date())
  }, [fetchDiffs])

  const handleLoadMore = async () => {
    // Load next 3 days by moving the end date back
    const newEndDate = new Date(currentEndDate.getTime() - 3 * 24 * 60 * 60 * 1000)
    setCurrentEndDate(newEndDate)
    await fetchDiffs(newEndDate, true)
  }

  const handleRetry = () => {
    setError(null)
    fetchDiffs(new Date())
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    })
  }

  if (loading) {
    return (
      <div className="container mx-auto p-6">
        <div className="flex items-center gap-2 mb-8">
          <Button variant="outline" size="sm" onClick={() => router.back()}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
          <h1 className="text-3xl font-bold">Code Changes</h1>
        </div>
        
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <Skeleton className="h-6 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
            </CardHeader>
            <CardContent>
              <Skeleton className="h-40 w-full" />
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto p-6">
      <div className="flex items-center gap-4 mb-8">
        <Button variant="outline" size="sm" onClick={() => router.back()}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back
        </Button>
        <div>
          <h1 className="text-3xl font-bold">Code Changes</h1>
          <p className="text-gray-600">
            Showing pull request changes in {owner}/{repo}
          </p>
        </div>
      </div>

      {error && (
        <Alert variant="destructive" className="mb-6">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription className="ml-2">
            {error}
            <Button variant="link" onClick={handleRetry} className="ml-2">
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      )}

      <div className="grid grid-cols-1 gap-6">
        {diffs.map((pr) => (
          <Card key={pr.number} className="overflow-hidden">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div>
                  <CardTitle className="text-xl flex items-center gap-2">
                    <GitCommit className="h-5 w-5 text-gray-500" />
                    {pr.title}
                  </CardTitle>
                  <CardDescription>
                    By {pr.author} on {formatDate(pr.created_at)}
                  </CardDescription>
                </div>
                <div className="flex items-center gap-4 text-sm">
                  <span className="flex items-center text-green-600">
                    <Plus className="h-4 w-4 mr-1" />
                    {pr.total_additions}
                  </span>
                  <span className="flex items-center text-red-600">
                    <Minus className="h-4 w-4 mr-1" />
                    {pr.total_deletions}
                  </span>
                  <span className="flex items-center text-gray-600">
                    <FileText className="h-4 w-4 mr-1" />
                    {pr.files?.length || 0} files
                  </span>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {pr.files?.map((file, index) => (
                  <div key={index} className="border rounded-lg p-4">
                    <div className="flex items-center justify-between mb-2">
                      <div className="font-mono text-sm truncate flex-1">{file.filename}</div>
                      <div className="flex items-center gap-3 text-sm">
                        <span className="text-green-600">+{file.additions}</span>
                        <span className="text-red-600">-{file.deletions}</span>
                      </div>
                    </div>
                    {file.patch && (
                      <pre className="bg-gray-50 p-4 rounded overflow-x-auto text-sm">
                        {file.patch}
                      </pre>
                    )}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        ))}

        {hasMore && (
          <div className="flex justify-center mt-6">
            <Button
              onClick={handleLoadMore}
              disabled={loadingMore}
              variant="outline"
              size="lg"
            >
              {loadingMore ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Loading...
                </>
              ) : (
                'Load More'
              )}
            </Button>
          </div>
        )}

        {!hasMore && diffs.length === 0 && !error && (
          <Card>
            <CardContent className="py-8">
              <div className="text-center text-gray-600">
                No pull requests found in this time period
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  )
} 