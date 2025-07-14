"use client"

import { redirect } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { ArrowLeft, ArrowRight, Github } from "lucide-react"

export default function Step2Page() {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold">Connect GitHub</h2>
          <span className="text-sm text-muted-foreground">Step 2 of 3</span>
        </div>
        <Progress value={66} className="h-2" />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Github className="h-5 w-5" />
            Connect to GitHub
          </CardTitle>
          <CardDescription>
            Connect your GitHub account to import repositories and collaborate with your team.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="rounded-lg border border-dashed p-6 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-gray-100">
              <Github className="h-6 w-6" />
            </div>
            <h3 className="mt-4 text-lg font-medium">GitHub Integration</h3>
            <p className="mt-2 text-sm text-muted-foreground">
              We&apos;ll use GitHub to sync your repositories and manage your projects. This integration requires read access
              to your repositories.
            </p>
            <Button className="mt-4" variant="outline">
              <Github className="mr-2 h-4 w-4" />
              Connect GitHub Account
            </Button>
          </div>

          <div className="rounded-lg bg-gray-50 p-4">
            <h4 className="text-sm font-medium">What permissions do we need?</h4>
            <ul className="mt-2 space-y-2 text-sm text-muted-foreground">
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Read access to your repositories</span>
              </li>
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Webhook access to receive repository events</span>
              </li>
              <li className="flex items-start">
                <span className="mr-2">•</span>
                <span>Organization access (if applicable)</span>
              </li>
            </ul>
          </div>

          <div className="flex justify-between pt-4">
            <Button variant="outline" onClick={() => redirect("/onboarding/step-1")}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back
            </Button>
            <Button onClick={() => redirect("/onboarding/step-3")}>
              Continue <ArrowRight className="ml-2 h-4 w-4" />
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
