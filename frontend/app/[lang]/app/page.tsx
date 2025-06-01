import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Github, Plus, LogOut, Check } from "lucide-react"
import Link from "next/link"

export default function DashboardPage() {
  return (
    <div className="container mx-auto py-10 space-y-8">
      <div className="flex justify-between items-center">
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <Button asChild>
          <Link href="/signout">
            <LogOut className="mr-2 h-4 w-4" />
            Sign Out
          </Link>
        </Button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Connected Accounts</CardTitle>
            <CardDescription>Manage your connected accounts and integrations</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between py-2">
              <div className="flex items-center">
                <Github className="h-5 w-5 mr-2" />
                <span>GitHub</span>
              </div>
              <span className="text-sm text-green-600 font-medium">Connected</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Repositories</CardTitle>
            <CardDescription>Your recently accessed GitHub repositories</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-sm text-muted-foreground">No repositories found</p>
              <Button variant="outline" size="sm">
                <Plus className="h-4 w-4 mr-2" />
                Import Repository
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Getting Started</CardTitle>
            <CardDescription>Complete these steps to set up your workspace</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-start">
                <div className="flex h-5 w-5 items-center justify-center rounded-full bg-green-100 text-green-600 mr-2">
                  <Check className="h-3 w-3" />
                </div>
                <div>
                  <p className="text-sm font-medium">Connect GitHub</p>
                  <p className="text-xs text-muted-foreground">GitHub account connected successfully</p>
                </div>
              </div>
              <div className="flex items-start">
                <div className="flex h-5 w-5 items-center justify-center rounded-full bg-gray-100 text-gray-600 mr-2">
                  <span className="text-xs">2</span>
                </div>
                <div>
                  <p className="text-sm font-medium">Import your first repository</p>
                  <p className="text-xs text-muted-foreground">Import a repository to get started</p>
                </div>
              </div>
              <div className="flex items-start">
                <div className="flex h-5 w-5 items-center justify-center rounded-full bg-gray-100 text-gray-600 mr-2">
                  <span className="text-xs">3</span>
                </div>
                <div>
                  <p className="text-sm font-medium">Invite team members</p>
                  <p className="text-xs text-muted-foreground">Collaborate with your team</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
