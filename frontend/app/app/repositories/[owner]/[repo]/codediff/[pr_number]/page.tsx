"use client"

import { useState, useEffect, useCallback, useMemo } from "react"
import { useParams, useRouter } from "next/navigation"
import { useSession } from "@/providers/session-provider"
import { createCodeDiffsService } from "@/domains/code-diffs/code-diffs-service"
import { PullRequestDiff, CodeDiffFile } from "@/domains/code-diffs/types"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { 
  ArrowLeft, 
  GitPullRequest, 
  ExternalLink, 
  FileText,
  Plus,
  Minus,
  Calendar,
  User,
  GitBranch,
  Eye,
  Clock
} from "lucide-react"

export default function PullRequestDetailPage() {
  const params = useParams()
  const router = useRouter()
  const session = useSession()
  const owner = params.owner as string
  const repo = params.repo as string
  const prNumber = parseInt(params.pr_number as string)

  const [prData, setPrData] = useState<PullRequestDiff | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedFile, setSelectedFile] = useState<CodeDiffFile | null>(null)

  // Memoize the service to prevent recreation on every render
  const codeDiffsService = useMemo(() => createCodeDiffsService(session), [session])

  const loadPullRequestData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      
      const response = await codeDiffsService.getSinglePRDiff(owner, repo, prNumber)
      setPrData(response.data)
    } catch (err) {
      console.error("Error loading pull request data:", err)
      setError(err instanceof Error ? err.message : "Failed to load pull request data")
    } finally {
      setLoading(false)
    }
  }, [codeDiffsService, owner, repo, prNumber])

  useEffect(() => {
    loadPullRequestData()
  }, [loadPullRequestData])

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const getStateColor = (state: string, mergedAt?: string) => {
    if (mergedAt) return "bg-green-100 text-green-800"
    if (state === "open") return "bg-blue-100 text-blue-800"
    return "bg-gray-100 text-gray-800"
  }

  const getStateText = (state: string, mergedAt?: string) => {
    if (mergedAt) return "Merged"
    if (state === "open") return "Open"
    return "Closed"
  }

  const getFileStatusColor = (status: string) => {
    switch (status) {
      case "added": return "bg-green-100 text-green-800"
      case "removed": return "bg-red-100 text-red-800"
      case "modified": return "bg-blue-100 text-blue-800"
      case "renamed": return "bg-yellow-100 text-yellow-800"
      default: return "bg-gray-100 text-gray-800"
    }
  }

  const getFileStatusIcon = (status: string) => {
    switch (status) {
      case "added": return <Plus className="h-4 w-4" />
      case "removed": return <Minus className="h-4 w-4" />
      case "modified": return <FileText className="h-4 w-4" />
      case "renamed": return <GitBranch className="h-4 w-4" />
      default: return <FileText className="h-4 w-4" />
    }
  }

  const renderPatchContent = (patch: string) => {
    if (!patch) return <p className="text-gray-500 italic">No patch content available</p>
    
    const lines = patch.split('\n')
    return (
      <div className="bg-gray-50 rounded-md p-4 font-mono text-sm overflow-x-auto">
        {lines.map((line, index) => {
          let className = ""
          if (line.startsWith('+')) className = "text-green-600 bg-green-50"
          else if (line.startsWith('-')) className = "text-red-600 bg-red-50"
          else if (line.startsWith('@')) className = "text-blue-600 bg-blue-50"
          
          return (
            <div key={index} className={`px-2 py-1 ${className}`}>
              {line}
            </div>
          )
        })}
      </div>
    )
  }

  if (loading) {
    return (
      <div className="container mx-auto p-6">
        <div className="mb-8">
          <Skeleton className="h-8 w-64 mb-4" />
          <Skeleton className="h-4 w-96" />
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <Skeleton className="h-64 w-full" />
          </div>
          <div>
            <Skeleton className="h-48 w-full" />
          </div>
        </div>
      </div>
    )
  }

  if (error || !prData) {
    return (
      <div className="container mx-auto p-6">
        <div className="text-center py-12">
          <div className="text-red-500 mb-4">
            <GitPullRequest className="h-12 w-12 mx-auto" />
          </div>
          <h2 className="text-xl font-semibold mb-2">Error Loading Pull Request</h2>
          <p className="text-gray-600 mb-4">{error || "Pull request not found"}</p>
          <Button onClick={loadPullRequestData} variant="outline">
            Try Again
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto p-6">
      {/* Header */}
      <div className="mb-8">
        <div className="flex justify-between items-start mb-4">
          <div className="flex items-center gap-4">
            <Button variant="outline" size="sm" onClick={() => router.back()}>
              <ArrowLeft className="h-4 w-4 mr-2" />
              Back
            </Button>
            <div>
              <h1 className="text-3xl font-bold flex items-center gap-2">
                <GitPullRequest className="h-6 w-6 text-blue-600" />
                #{prData.pr_number} {prData.pr_title}
              </h1>
              <p className="text-gray-600">
                {owner}/{repo} • by {prData.pr_author}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button 
              variant="outline" 
              onClick={() => window.open(prData.pr_html_url, '_blank')}
            >
              <ExternalLink className="h-4 w-4 mr-2" />
              View on GitHub
            </Button>
          </div>
        </div>

        {/* PR Status and Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-2xl font-bold text-blue-600">{prData.total_files_changed}</p>
                  <p className="text-sm text-gray-600">Files Changed</p>
                </div>
                <FileText className="h-8 w-8 text-blue-500" />
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-2xl font-bold text-green-600">{prData.total_additions}</p>
                  <p className="text-sm text-gray-600">Additions</p>
                </div>
                <Plus className="h-8 w-8 text-green-500" />
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-2xl font-bold text-red-600">{prData.total_deletions}</p>
                  <p className="text-sm text-gray-600">Deletions</p>
                </div>
                <Minus className="h-8 w-8 text-red-500" />
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <Badge className={getStateColor(prData.pr_state, prData.pr_merged_at)}>
                    {getStateText(prData.pr_state, prData.pr_merged_at)}
                  </Badge>
                  <p className="text-sm text-gray-600 mt-1">Status</p>
                </div>
                <GitPullRequest className="h-8 w-8 text-gray-500" />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Files and Diffs */}
          <div className="lg:col-span-2">
            <Tabs defaultValue="files" className="w-full">
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="files">Files ({prData.files.length})</TabsTrigger>
                <TabsTrigger value="overview">Overview</TabsTrigger>
              </TabsList>
              
              <TabsContent value="files" className="mt-6">
                <Card>
                  <CardHeader>
                    <CardTitle>Changed Files</CardTitle>
                    <CardDescription>
                      {prData.files.length} files were changed in this pull request
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {prData.files.map((file, index) => (
                        <div key={index} className="border rounded-lg p-4 hover:bg-gray-50 transition-colors">
                          <div className="flex items-center justify-between mb-3">
                            <div className="flex items-center gap-3">
                              <Badge className={getFileStatusColor(file.status)}>
                                {getFileStatusIcon(file.status)}
                                {file.status}
                              </Badge>
                              <span className="font-mono text-sm">{file.filename}</span>
                              {file.previous_filename && (
                                <span className="text-gray-500 text-sm">
                                  → {file.previous_filename}
                                </span>
                              )}
                            </div>
                            <div className="flex items-center gap-2 text-sm">
                              <span className="text-green-600">+{file.additions}</span>
                              <span className="text-red-600">-{file.deletions}</span>
                            </div>
                          </div>
                          
                          {file.patch && (
                            <div className="mt-3">
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => setSelectedFile(selectedFile?.filename === file.filename ? null : file)}
                              >
                                <Eye className="h-4 w-4 mr-2" />
                                {selectedFile?.filename === file.filename ? 'Hide' : 'Show'} Diff
                              </Button>
                              
                              {selectedFile?.filename === file.filename && (
                                <div className="mt-3">
                                  {renderPatchContent(file.patch)}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>
              
              <TabsContent value="overview" className="mt-6">
                <Card>
                  <CardHeader>
                    <CardTitle>Pull Request Overview</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <div>
                        <h3 className="font-semibold mb-2">Description</h3>
                        <p className="text-gray-700 whitespace-pre-wrap">
                          {prData.pr_title}
                        </p>
                      </div>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <h3 className="font-semibold mb-2">Timeline</h3>
                          <div className="space-y-2 text-sm">
                            <div className="flex items-center gap-2">
                              <Calendar className="h-4 w-4 text-gray-400" />
                              <span>Created: {formatDate(prData.pr_created_at)}</span>
                            </div>
                            <div className="flex items-center gap-2">
                              <Clock className="h-4 w-4 text-gray-400" />
                              <span>Updated: {formatDate(prData.pr_updated_at)}</span>
                            </div>
                            {prData.pr_merged_at && (
                              <div className="flex items-center gap-2">
                                <GitPullRequest className="h-4 w-4 text-green-400" />
                                <span>Merged: {formatDate(prData.pr_merged_at)}</span>
                              </div>
                            )}
                          </div>
                        </div>
                        
                        <div>
                          <h3 className="font-semibold mb-2">Author</h3>
                          <div className="flex items-center gap-2">
                            <User className="h-4 w-4 text-gray-400" />
                            <span>{prData.pr_author}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </div>

          {/* Sidebar */}
          <div className="lg:col-span-1">
            <Card className="sticky top-6">
              <CardHeader>
                <CardTitle>Quick Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <Button 
                  className="w-full" 
                  onClick={() => window.open(prData.pr_html_url, '_blank')}
                >
                  <ExternalLink className="h-4 w-4 mr-2" />
                  View on GitHub
                </Button>
                
                <Button 
                  variant="outline" 
                  className="w-full"
                  onClick={() => router.push(`/app/repositories/${owner}/${repo}/codediff`)}
                >
                  <ArrowLeft className="h-4 w-4 mr-2" />
                  Back to List
                </Button>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
} 