"use client"

import {  useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { ArrowRight, Upload, X } from "lucide-react"
import { useState } from "react"
import { useSession } from "@/providers/session-provider"

export default function CreateProjectPage() {
  const [projectName, setProjectName] = useState("")
  const [instructions, setInstructions] = useState("")
  const [file, setFile] = useState<File | null>(null)
  const router = useRouter()
  const session = useSession()
  
  const handleSaveAndContinue = async () => {
    if (!projectName.trim()) {
      alert("Please enter a project name.")
      return
    }

    const formData = new FormData();
    formData.append('name', projectName);
    formData.append('prompt_instructions_style', instructions);
    if (file) {
      formData.append('file', file);
    }

    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/projects`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${session?.access_token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: "Failed to save project." }));
        throw new Error(errorData.detail || 'Failed to save project.');
      }

      await response.json(); 
    } catch (error) {
      console.error("Failed to save project:", error);
      alert(error instanceof Error ? error.message : "An unexpected error occurred while saving the project.");
      return;
    }
    router.push("/en/app/github")
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0] || null
    
    if (selectedFile) {
      if (selectedFile.type !== 'application/pdf') {
        alert('Please select a PDF file only.')
        e.target.value = '' // Clear the input
        return
      }
      setFile(selectedFile)
    } else {
      setFile(null)
    }
  }

  const handleDeleteFile = () => {
    setFile(null)
    const fileInput = document.getElementById('file') as HTMLInputElement
    if (fileInput) {
      fileInput.value = ''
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
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="instructions" className="text-base font-medium">Instructions for Product Updates</Label>
          <Textarea
            id="instructions"
            value={instructions}
            onChange={(e) => setInstructions(e.target.value)}
            placeholder="e.g., Write in a friendly and enthusiastic tone. Focus on new features and bug fixes. Mention the impact on users."
            className="min-h-[288px] text-base"
          />
          <p className="text-sm text-muted-foreground">
            Describe how your product updates should be written (e.g., tone, style, key information to include). This will guide the AI.
          </p>
        </div>

        <div className="space-y-2">
          <Label htmlFor="file" className="text-base font-medium">Upload Project File (Optional)</Label>
          <div className="flex items-center gap-4">
            <Input
              id="file"
              type="file"
              accept=".pdf"
              onChange={handleFileChange}
              className="text-base"
            />
            {file && (
              <div className="flex items-center gap-2">
                <p className="text-sm text-muted-foreground">
                  Selected: {file.name}
                </p>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={handleDeleteFile}
                  className="h-6 w-6 p-0 text-red-500 hover:text-red-700 hover:bg-red-50"
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            )}
          </div>
          <p className="text-sm text-muted-foreground">
            Upload any additional documentation or files related to your project. Only PDF files are allowed.
          </p>
        </div>

        <div className="pt-4 flex justify-end">
          <Button type="submit" size="lg">
            Save and Continue <ArrowRight className="ml-2 h-5 w-5" />
          </Button>
        </div>
      </form>
    </div>
  )
}
