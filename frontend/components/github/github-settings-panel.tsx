"use client"

import { useState } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Switch } from "@/components/ui/switch"
import { Label } from "@/components/ui/label"
import { AlertTriangle } from "lucide-react"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { disconnectGitHub } from "@/lib/github-actions"

export default function GitHubSettingsPanel() {
  const [autoSync, setAutoSync] = useState(true)
  const [webhooks, setWebhooks] = useState(true)
  const [isDisconnecting, setIsDisconnecting] = useState(false)

  const handleDisconnect = async () => {
    try {
      setIsDisconnecting(true)
      await disconnectGitHub()
      window.location.reload()
    } catch (error) {
      console.error("Failed to disconnect GitHub:", error)
    } finally {
      setIsDisconnecting(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>GitHub Settings</CardTitle>
        <CardDescription>Manage your GitHub integration settings</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label htmlFor="auto-sync">Automatic Sync</Label>
              <p className="text-xs text-muted-foreground">Automatically sync changes from GitHub</p>
            </div>
            <Switch id="auto-sync" checked={autoSync} onCheckedChange={setAutoSync} />
          </div>

          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label htmlFor="webhooks">Webhooks</Label>
              <p className="text-xs text-muted-foreground">Receive real-time updates via GitHub webhooks</p>
            </div>
            <Switch id="webhooks" checked={webhooks} onCheckedChange={setWebhooks} />
          </div>
        </div>

        <div className="pt-4 border-t">
          <h3 className="text-sm font-medium mb-2">Danger Zone</h3>
          <Dialog>
            <DialogTrigger asChild>
              <Button variant="destructive" size="sm">
                Disconnect GitHub
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle className="flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-red-500" />
                  Disconnect GitHub
                </DialogTitle>
                <DialogDescription>
                  Are you sure you want to disconnect your GitHub account? This will remove all repository connections
                  and webhook integrations.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter>
                <Button variant="outline" disabled={isDisconnecting}>
                  Cancel
                </Button>
                <Button variant="destructive" onClick={handleDisconnect} disabled={isDisconnecting}>
                  {isDisconnecting ? "Disconnecting..." : "Disconnect"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </CardContent>
    </Card>
  )
}
