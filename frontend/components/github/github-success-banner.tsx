"use client"

import { useEffect, useState } from "react"
import { useSearchParams } from "next/navigation"
import { CheckCircle2, X, AlertCircle } from "lucide-react"

export default function GitHubSuccessBanner() {
  const searchParams = useSearchParams()
  const [show, setShow] = useState(false)
  const [message, setMessage] = useState("")
  const [type, setType] = useState<"success" | "error">("success")

  useEffect(() => {
    const connected = searchParams.get("connected")
    const error = searchParams.get("error")

    if (connected === "true") {
      setMessage("GitHub account connected successfully!")
      setType("success")
      setShow(true)

      // Auto-hide after 5 seconds
      setTimeout(() => setShow(false), 5000)
    } else if (error) {
      const errorMessages: Record<string, string> = {
        no_code: "No authorization code received from GitHub",
        invalid_state: "Invalid state parameter - possible CSRF attack",
        callback_failed: "Failed to complete GitHub authentication",
        access_denied: "GitHub access was denied",
      }

      setMessage(errorMessages[error] || `GitHub connection failed: ${error}`)
      setType("error")
      setShow(true)
    }
  }, [searchParams])

  if (!show) return null

  return (
    <div
      className={`fixed top-4 right-4 z-50 max-w-md p-4 rounded-lg shadow-lg border ${
        type === "success" ? "bg-green-50 border-green-200 text-green-800" : "bg-red-50 border-red-200 text-red-800"
      }`}
    >
      <div className="flex items-start">
        <div className="flex-shrink-0">
          {type === "success" ? (
            <CheckCircle2 className="h-5 w-5 text-green-500" />
          ) : (
            <AlertCircle className="h-5 w-5 text-red-500" />
          )}
        </div>
        <div className="ml-3 flex-1">
          <p className="text-sm font-medium">{message}</p>
        </div>
        <div className="ml-4 flex-shrink-0">
          <button
            onClick={() => setShow(false)}
            className="inline-flex rounded-md p-1.5 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-gray-500"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  )
}
