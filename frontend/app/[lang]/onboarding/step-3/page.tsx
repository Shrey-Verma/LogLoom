"use client"

import { redirect } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { ArrowLeft, Check, Home } from "lucide-react"

export default function Step3Page() {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold">Workspace Setup</h2>
          <span className="text-sm text-muted-foreground">Step 3 of 3</span>
        </div>
        <Progress value={100} className="h-2" />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Home className="h-5 w-5" />
            Set up your workspace
          </CardTitle>
          <CardDescription>Configure your workspace settings to get started.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4">
            <div className="space-y-2">
              <label htmlFor="workspaceName" className="text-sm font-medium">
                Workspace name
              </label>
              <input
                id="workspaceName"
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                placeholder="Enter workspace name"
                defaultValue="My Workspace"
              />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Workspace type</label>
              <div className="grid grid-cols-2 gap-4">
                <div className="flex items-center space-x-2">
                  <input type="radio" id="personal" name="workspaceType" defaultChecked />
                  <label htmlFor="personal" className="text-sm">
                    Personal
                  </label>
                </div>
                <div className="flex items-center space-x-2">
                  <input type="radio" id="team" name="workspaceType" />
                  <label htmlFor="team" className="text-sm">
                    Team
                  </label>
                </div>
              </div>
            </div>

            <div className="rounded-lg bg-green-50 p-4 mt-6">
              <div className="flex">
                <div className="flex-shrink-0">
                  <Check className="h-5 w-5 text-green-500" />
                </div>
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-green-800">GitHub connected successfully</h3>
                  <div className="mt-2 text-sm text-green-700">
                    <p>Your GitHub account has been connected. You can now import repositories.</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="flex justify-between pt-4">
              <Button variant="outline" onClick={() => redirect("/onboarding/step-2")}>
                <ArrowLeft className="mr-2 h-4 w-4" />
                Back
              </Button>
              <Button onClick={() => redirect("/dashboard")}>Complete Setup</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
