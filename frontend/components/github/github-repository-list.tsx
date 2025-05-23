"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Search, RefreshCw } from "lucide-react"
import { fetchGitHubRepositories } from "@/lib/github-actions"

type Repository = {
  id: number
  name: string
  fullName: string
  description: string | null
  private: boolean
  selected: boolean
}

export default function GitHubRepositoryList() {
  const [repositories, setRepositories] = useState<Repository[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState("")

  useEffect(() => {
    loadRepositories()
  }, [])

  const loadRepositories = async () => {
    try {
      setIsLoading(true)
      const repos = await fetchGitHubRepositories()
      setRepositories(repos.map((repo) => ({ ...repo, selected: false })))
    } catch (error) {
      console.error("Failed to fetch repositories:", error)
    } finally {
      setIsLoading(false)
    }
  }

  const toggleRepository = (id: number) => {
    setRepositories((repos) => repos.map((repo) => (repo.id === id ? { ...repo, selected: !repo.selected } : repo)))
  }

  const filteredRepositories = repositories.filter(
    (repo) =>
      repo.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      repo.description?.toLowerCase().includes(searchQuery.toLowerCase()),
  )

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Repositories</CardTitle>
          <CardDescription>Loading your GitHub repositories...</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex justify-center py-8">
            <RefreshCw className="h-8 w-8 animate-spin text-gray-400" />
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Repositories</CardTitle>
        <CardDescription>Select repositories to import from your GitHub account</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-gray-500" />
          <Input
            type="search"
            placeholder="Search repositories..."
            className="pl-8"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        {filteredRepositories.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            {searchQuery ? "No repositories match your search" : "No repositories found"}
          </div>
        ) : (
          <div className="space-y-2">
            {filteredRepositories.map((repo) => (
              <div key={repo.id} className="flex items-start space-x-3 p-3 rounded-md hover:bg-gray-50">
                <Checkbox
                  id={`repo-${repo.id}`}
                  checked={repo.selected}
                  onCheckedChange={() => toggleRepository(repo.id)}
                />
                <div className="space-y-1">
                  <label htmlFor={`repo-${repo.id}`} className="text-sm font-medium cursor-pointer">
                    {repo.name}
                    {repo.private && (
                      <span className="ml-2 text-xs bg-gray-100 text-gray-700 px-1.5 py-0.5 rounded">Private</span>
                    )}
                  </label>
                  {repo.description && <p className="text-xs text-gray-500">{repo.description}</p>}
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="flex justify-end space-x-2 pt-4">
          <Button variant="outline" size="sm" onClick={loadRepositories}>
            <RefreshCw className="h-3.5 w-3.5 mr-1" />
            Refresh
          </Button>
          <Button size="sm">Import Selected</Button>
        </div>
      </CardContent>
    </Card>
  )
}
