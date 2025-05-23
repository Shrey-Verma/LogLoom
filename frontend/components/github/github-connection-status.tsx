"use client"

import { useEffect, useState } from "react"
import { Badge } from "@/components/ui/badge"
import { CheckCircle2, XCircle } from "lucide-react"
import { getGitHubConnectionStatus } from "@/lib/github-actions"

export default function GitHubConnectionStatus() {
  const [status, setStatus] = useState<"connected" | "disconnected" | "loading">("loading")
  const [username, setUsername] = useState<string | null>(null)

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const { isConnected, username } = await getGitHubConnectionStatus()
        setStatus(isConnected ? "connected" : "disconnected")
        setUsername(username)
      } catch (error) {
        console.error("Failed to fetch GitHub connection status:", error)
        setStatus("disconnected")
      }
    }

    fetchStatus()
  }, [])

  if (status === "loading") {
    return (
      <div className="flex justify-center py-2">
        <div className="animate-pulse flex space-x-2 items-center">
          <div className="h-2 w-2 bg-gray-300 rounded-full"></div>
          <div className="h-2 w-2 bg-gray-300 rounded-full"></div>
          <div className="h-2 w-2 bg-gray-300 rounded-full"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex items-center justify-between py-2">
      <div className="flex items-center">
        <span className="text-sm font-medium">Status:</span>
      </div>

      {status === "connected" ? (
        <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200 flex items-center">
          <CheckCircle2 className="h-3 w-3 mr-1" />
          Connected as {username}
        </Badge>
      ) : (
        <Badge variant="outline" className="bg-gray-50 text-gray-700 border-gray-200 flex items-center">
          <XCircle className="h-3 w-3 mr-1" />
          Not connected
        </Badge>
      )}
    </div>
  )
}
