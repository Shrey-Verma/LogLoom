"use client"

import { useState, useEffect, useCallback, useMemo } from "react"
import { useParams, useRouter } from "next/navigation"
import { useSession } from "@/providers/session-provider"
import { createCodeDiffsService } from "@/domains/code-diffs/code-diffs-service"
import { 
  PaginatedCodeDiffsResponse, 
  CodeDiffFilters 
} from "@/domains/code-diffs/types"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { 
  ArrowLeft, 
  GitPullRequest, 
  ExternalLink, 
  Filter, 
  Download,
  ChevronLeft,
  ChevronRight,
  Plus,
  Minus,
  FileText,
  Calendar,
  Search
} from "lucide-react"

export default function CodeDiffsPage() {
  const params = useParams()
  const router = useRouter()
  const session = useSession()
  const owner = params.owner as string
  const repo = params.repo as string

  const [data, setData] = useState<PaginatedCodeDiffsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filters, setFilters] = useState<CodeDiffFilters>({
    state: "all"
  })
  const [currentPage, setCurrentPage] = useState(1)
  const [perPage, setPerPage] = useState(10)
  const [searchTerm, setSearchTerm] = useState("")

  // Memoize the service to prevent recreation on every render
  const codeDiffsService = useMemo(() => createCodeDiffsService(session), [session])

  const loadCodeDiffs = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      
      const response = await codeDiffsService.getPaginatedCodeDiffs(
        owner,
        repo,
        currentPage,
        perPage,
        filters
      )
      
      setData(response)
    } catch (err) {
      console.error("Error loading code diffs:", err)
      setError(err instanceof Error ? err.message : "Failed to load code diffs")
    } finally {
      setLoading(false)
    }
  }, [codeDiffsService, owner, repo, currentPage, perPage, filters])

  useEffect(() => {
    loadCodeDiffs()
  }, [loadCodeDiffs])

  const handleFilterChange = (key: keyof CodeDiffFilters, value: string | number | undefined) => {
    setFilters(prev => ({ ...prev, [key]: value }))
    setCurrentPage(1) // Reset to first page when filters change
  }

  const handleExport = async () => {
    try {
      const blob = await codeDiffsService.exportCodeDiffs(owner, repo, 'json')
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${owner}-${repo}-code-diffs.json`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (err) {
      console.error("Error exporting code diffs:", err)
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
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

  const filteredPRs = data?.pull_requests.filter(pr => 
    searchTerm === "" || 
    pr.pr_title.toLowerCase().includes(searchTerm.toLowerCase()) ||
    pr.pr_author.toLowerCase().includes(searchTerm.toLowerCase())
  ) || []

  if (loading && !data) {
    return (
      <div className="container mx-auto p-6">
        <div className="mb-8">
          <Skeleton className="h-8 w-64 mb-4" />
          <Skeleton className="h-4 w-96" />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i}>
              <CardHeader>
                <Skeleton className="h-6 w-full mb-2" />
                <Skeleton className="h-4 w-3/4" />
              </CardHeader>
              <CardContent>
                <Skeleton className="h-4 w-full mb-2" />
                <Skeleton className="h-4 w-2/3" />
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
        <div className="text-center py-12">
          <div className="text-red-500 mb-4">
            <GitPullRequest className="h-12 w-12 mx-auto" />
          </div>
          <h2 className="text-xl font-semibold mb-2">Error Loading Code Diffs</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <Button onClick={loadCodeDiffs} variant="outline">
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
        <div className="flex justify-between items-center mb-4">
          <div className="flex items-center gap-4">
            <Button variant="outline" size="sm" onClick={() => router.back()}>
              <ArrowLeft className="h-4 w-4 mr-2" />
              Back
            </Button>
            <div>
              <h1 className="text-3xl font-bold flex items-center gap-2">
                <GitPullRequest className="h-6 w-6 text-blue-600" />
                Code Diffs
              </h1>
              <p className="text-gray-600">
                {owner}/{repo} • {data?.total_count || 0} pull requests
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={handleExport}>
              <Download className="h-4 w-4 mr-2" />
              Export
            </Button>
          </div>
        </div>

        {/* Filters */}
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Filter className="h-5 w-5" />
              Filters
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div>
                <label className="text-sm font-medium mb-2 block">Search</label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    placeholder="Search PRs..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-10"
                  />
                </div>
              </div>
              
              <div>
                <label className="text-sm font-medium mb-2 block">State</label>
                <Select 
                  value={filters.state || "all"} 
                  onValueChange={(value) => handleFilterChange("state", value)}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All</SelectItem>
                    <SelectItem value="open">Open</SelectItem>
                    <SelectItem value="closed">Closed</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <label className="text-sm font-medium mb-2 block">Min Additions</label>
                <Input
                  type="number"
                  placeholder="0"
                  value={filters.min_additions || ""}
                  onChange={(e) => handleFilterChange("min_additions", e.target.value ? parseInt(e.target.value) : undefined)}
                />
              </div>

              <div>
                <label className="text-sm font-medium mb-2 block">Min Deletions</label>
                <Input
                  type="number"
                  placeholder="0"
                  value={filters.min_deletions || ""}
                  onChange={(e) => handleFilterChange("min_deletions", e.target.value ? parseInt(e.target.value) : undefined)}
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Pull Requests Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          {filteredPRs.map((pr) => (
            <Card key={pr.pr_number} className="hover:shadow-md transition-shadow">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                                         <CardTitle className="text-lg mb-2">
                       #{pr.pr_number} {pr.pr_title}
                     </CardTitle>
                    <div className="flex items-center gap-2 mb-3">
                      <Badge className={getStateColor(pr.pr_state, pr.pr_merged_at)}>
                        {getStateText(pr.pr_state, pr.pr_merged_at)}
                      </Badge>
                      <span className="text-sm text-gray-500">
                        by {pr.pr_author}
                      </span>
                    </div>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-1">
                      <FileText className="h-4 w-4 text-gray-400" />
                      <span>{pr.total_files_changed} files</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-green-600 flex items-center gap-1">
                        <Plus className="h-3 w-3" />
                        {pr.total_additions}
                      </span>
                      <span className="text-red-600 flex items-center gap-1">
                        <Minus className="h-3 w-3" />
                        {pr.total_deletions}
                      </span>
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-1 text-sm text-gray-500">
                    <Calendar className="h-4 w-4" />
                    <span>Updated {formatDate(pr.pr_updated_at)}</span>
                  </div>

                  <div className="flex items-center gap-2 pt-2">
                    <Button 
                      size="sm" 
                      className="flex-1"
                      onClick={() => router.push(`/app/repositories/${owner}/${repo}/codediff/${pr.pr_number}`)}
                    >
                      View Details
                    </Button>
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={() => window.open(pr.pr_html_url, '_blank')}
                    >
                      <ExternalLink className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Pagination */}
        {data && data.total_count > 0 && (
          <div className="flex items-center justify-between">
            <div className="text-sm text-gray-600">
              Showing {((currentPage - 1) * perPage) + 1} to {Math.min(currentPage * perPage, data.total_count)} of {data.total_count} results
            </div>
            
            <div className="flex items-center gap-2">
              <Select value={perPage.toString()} onValueChange={(value) => setPerPage(parseInt(value))}>
                <SelectTrigger className="w-20">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="5">5</SelectItem>
                  <SelectItem value="10">10</SelectItem>
                  <SelectItem value="20">20</SelectItem>
                  <SelectItem value="50">50</SelectItem>
                </SelectContent>
              </Select>
              
              <div className="flex items-center gap-1">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                  disabled={!data.has_previous}
                >
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                
                <span className="px-3 py-2 text-sm">
                  Page {currentPage} of {data.pagination.total_pages}
                </span>
                
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(prev => prev + 1)}
                  disabled={!data.has_next}
                >
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </div>
        )}

        {filteredPRs.length === 0 && !loading && (
          <div className="text-center py-12">
            <GitPullRequest className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold mb-2">No pull requests found</h3>
            <p className="text-gray-600">
              {searchTerm ? "Try adjusting your search terms or filters." : "This repository doesn't have any pull requests yet."}
            </p>
          </div>
        )}
      </div>
    </div>
  )
} 