"use client"

import { redirect } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { ArrowRight, Loader2 } from "lucide-react"
import { useState } from "react"

export default function CreateProjectPage() {
  const [projectName, setProjectName] = useState("")
  const [instructions, setInstructions] = useState("")
  const [isLoading, setIsLoading] = useState(false)

  const handleSaveAndContinue = async () => {
    if (!projectName.trim()) {
      alert("Please enter a project name.")
      return
    }
    
    setIsLoading(true)
    try {
      // TODO: Save project details to backend
      // For now, redirecting to the next step (e.g., GitHub connection)
      redirect("/en/app/github")
    } catch (error) {
      console.error(error)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="space-y-8">
      <div className="space-y-2 text-center">
        <h1 className="text-2xl font-bold tracking-tight">Create your Project</h1>
        <p className="text-muted-foreground text-sm">
          Start by giving your project a name and defining how your <strong>product updates</strong> should be generated.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          handleSaveAndContinue()
        }}
        className="space-y-6"
      >
        <div className="space-y-2">
          <Label htmlFor="projectName" className="text-base font-medium">Project Name</Label>
          <Input
            id="projectName"
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
            placeholder="e.g., My Awesome App"
            required
            className="text-base"
            disabled={isLoading}
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="instructions" className="text-base font-medium">Instructions for Product Updates</Label>
          <Textarea
            id="instructions"
            value={instructions}
            onChange={(e) => setInstructions(e.target.value)}
            placeholder="e.g., Write in a friendly and enthusiastic tone. Focus on new features and bug fixes. Mention the impact on users."
            className="min-h-[120px] text-base"
            disabled={isLoading}
          />
          <p className="text-sm text-muted-foreground">
            Describe how your product updates should be written (e.g., tone, style, key information to include). This will guide the AI.
          </p>
        </div>

        <div className="pt-4 flex justify-end">
          <Button type="submit" size="lg" disabled={isLoading}>
            {isLoading ? (
              <>
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                Saving...
              </>
            ) : (
              <>
                Save and Continue <ArrowRight className="ml-2 h-5 w-5" />
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  )
}
