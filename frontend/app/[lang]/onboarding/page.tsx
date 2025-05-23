"use client"

import { redirect } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { ArrowRight, User } from "lucide-react"

export default function Step1Page() {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold">Personal Information</h2>
          <span className="text-sm text-muted-foreground">Step 1 of 3</span>
        </div>
        <Progress value={33} className="h-2" />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <User className="h-5 w-5" />
            Tell us about yourself
          </CardTitle>
          <CardDescription>This information will be used to personalize your experience.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <label htmlFor="firstName" className="text-sm font-medium">
                  First name
                </label>
                <input
                  id="firstName"
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  placeholder="Enter your first name"
                />
              </div>
              <div className="space-y-2">
                <label htmlFor="lastName" className="text-sm font-medium">
                  Last name
                </label>
                <input
                  id="lastName"
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  placeholder="Enter your last name"
                />
              </div>
            </div>
            <div className="space-y-2">
              <label htmlFor="jobTitle" className="text-sm font-medium">
                Job title
              </label>
              <input
                id="jobTitle"
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                placeholder="Enter your job title"
              />
            </div>
            <div className="space-y-2">
              <label htmlFor="company" className="text-sm font-medium">
                Company
              </label>
              <input
                id="company"
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                placeholder="Enter your company name"
              />
            </div>
            <div className="pt-4 flex justify-end">
              <Button onClick={() => redirect("/onboarding/step-2")}>
                Continue <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
