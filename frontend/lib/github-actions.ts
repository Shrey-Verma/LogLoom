"use server"

import { redirect } from "next/navigation"
import { cookies } from "next/headers"
import { v4 as uuidv4 } from 'uuid'

export async function initiateGitHubOAuth() {
  const clientId = process.env.GITHUB_CLIENT_ID
  const redirectUri = `${process.env.NEXT_PUBLIC_APP_URL}/api/auth/github/callback`
  const scope = "repo,read:user,user:email"
  
  // Generate state before using it
  const state = uuidv4()

  // Store the state in a cookie for CSRF protection
  const cookieStore = await cookies()
  cookieStore.set("github_oauth_state", state, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    maxAge: 600, // 10 minutes
  })

  const authUrl = `https://github.com/login/oauth/authorize?client_id=${clientId}&redirect_uri=${encodeURIComponent(redirectUri)}&scope=${encodeURIComponent(scope)}&state=${state}`

  redirect(authUrl)
}

export async function getGitHubConnectionStatus() {
  // Check if user has a GitHub token stored (in a real app, this would check your database)
  const token = (await cookies()).get("github_access_token")?.value

  if (!token) {
    return {
      isConnected: false,
      username: null,
    }
  }

  try {
    // Fetch user info from GitHub API
    const response = await fetch("https://api.github.com/user", {
      headers: {
        Authorization: `Bearer ${token}`,
        "User-Agent": "GitHub-Integration-App",
      },
    })

    if (!response.ok) {
      return {
        isConnected: false,
        username: null,
      }
    }

    const user = await response.json()
    return {
      isConnected: true,
      username: user.login,
    }
  } catch (error) {
    console.error("Error checking GitHub connection:", error)
    return {
      isConnected: false,
      username: null,
    }
  }
}

interface GitHubRepository {
  id: number
  name: string
  full_name: string
  description: string | null
  private: boolean
}

export async function fetchGitHubRepositories() {
  try {
    const cookieStore = await cookies()
    const accessToken = cookieStore.get("github_access_token")?.value

    if (!accessToken) {
      return []
    }

    const response = await fetch("https://api.github.com/user/repos", {
      headers: {
        Authorization: `Bearer ${accessToken}`,
        Accept: "application/vnd.github.v3+json",
      },
    })

    if (!response.ok) {
      console.error("GitHub API error:", response.status, await response.text())
      return [] // Return empty array on error
    }

    const repos: GitHubRepository[] = await response.json()
    return repos.map((repo) => ({
      id: repo.id,
      name: repo.name,
      fullName: repo.full_name,
      description: repo.description,
      private: repo.private,
    }))
  } catch (error) {
    console.error("Error fetching repositories:", error)
    return [] // Return empty array on error
  }
}

export async function disconnectGitHub() {
  // Remove the GitHub token cookie
  const cookieStore = await cookies()
  cookieStore.delete("github_access_token")
  cookieStore.delete("github_oauth_state")

  return { success: true }
}
