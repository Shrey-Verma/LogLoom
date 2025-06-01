"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Calendar, Clock } from "lucide-react";

interface WeekData {
  id: string;
  title: string;
  description: string;
  status: "current" | "upcoming" | "completed";
  startDate: string;
  endDate: string;
  details: string;
}

const weeksData: WeekData[] = [
  {
    id: "current",
    title: "Current Week",
    description: "This is the current active week",
    status: "current",
    startDate: "Dec 23, 2024",
    endDate: "Dec 29, 2024",
    details: "Focus on completing ongoing projects and preparing for the upcoming sprint. Key deliverables include finalizing the user authentication system and implementing the dashboard layout. Team standup meetings scheduled for Monday, Wednesday, and Friday at 9:00 AM."
  },
  {
    id: "week-1",
    title: "Week 1",
    description: "First week of the project cycle",
    status: "completed",
    startDate: "Dec 16, 2024",
    endDate: "Dec 22, 2024",
    details: "Initial setup and planning phase completed successfully. Established project repository, configured development environment, and conducted stakeholder meetings. All team members onboarded and familiar with the project scope and objectives."
  },
  {
    id: "week-2",
    title: "Week 2", 
    description: "Second week focusing on core features",
    status: "upcoming",
    startDate: "Dec 30, 2024",
    endDate: "Jan 5, 2025",
    details: "Planned activities include implementing core business logic, setting up API endpoints, and beginning frontend component development. Expected deliverables: user management system, basic CRUD operations, and initial UI components."
  },
  {
    id: "week-3",
    title: "Week 3",
    description: "Third week for integration and testing",
    status: "upcoming", 
    startDate: "Jan 6, 2025",
    endDate: "Jan 12, 2025",
    details: "Integration week focusing on connecting frontend and backend systems. Comprehensive testing of all implemented features, bug fixes, and performance optimization. User acceptance testing begins with key stakeholders."
  },
  {
    id: "week-4",
    title: "Week 4",
    description: "Final week for polishing and deployment",
    status: "upcoming",
    startDate: "Jan 13, 2025", 
    endDate: "Jan 19, 2025",
    details: "Final polishing phase including UI/UX improvements, documentation completion, and deployment preparation. Security audits, final testing, and preparation for production release. Team retrospective and planning for next cycle."
  }
];

export default function WeeksPage() {
  const [selectedWeek, setSelectedWeek] = useState<WeekData>(weeksData[0]);

  const getStatusColor = (status: WeekData["status"]) => {
    switch (status) {
      case "current":
        return "bg-blue-100 text-blue-800 border-blue-200";
      case "completed":
        return "bg-green-100 text-green-800 border-green-200";
      case "upcoming":
        return "bg-gray-100 text-gray-800 border-gray-200";
      default:
        return "bg-gray-100 text-gray-800 border-gray-200";
    }
  };

  const getStatusIcon = (status: WeekData["status"]) => {
    switch (status) {
      case "current":
        return <Clock className="h-4 w-4" />;
      case "completed":
        return <Calendar className="h-4 w-4" />;
      case "upcoming":
        return <Calendar className="h-4 w-4" />;
      default:
        return <Calendar className="h-4 w-4" />;
    }
  };

  return (
    <div className="container mx-auto py-10">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Week Management</h1>
        <p className="text-muted-foreground mt-2">Navigate through different weeks and view their details</p>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[600px]">
        {/* Left Sidebar - Week Navigation */}
        <div className="lg:col-span-1">
          <Card className="h-full">
            <CardHeader>
              <CardTitle className="text-lg">Weeks</CardTitle>
              <CardDescription>Select a week to view details</CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[480px]">
                <div className="p-4 space-y-2">
                  {weeksData.map((week) => (
                    <Button
                      key={week.id}
                      variant={selectedWeek.id === week.id ? "default" : "ghost"}
                      className="w-full justify-start h-auto p-3 flex-col items-start"
                      onClick={() => setSelectedWeek(week)}
                    >
                      <div className="flex items-center w-full justify-between mb-1">
                        <span className="font-medium">{week.title}</span>
                        <div className={`px-2 py-1 rounded-full text-xs border flex items-center gap-1 ${getStatusColor(week.status)}`}>
                          {getStatusIcon(week.status)}
                          {week.status}
                        </div>
                      </div>
                      <span className="text-xs text-left text-muted-foreground">
                        {week.description}
                      </span>
                      <span className="text-xs text-left text-muted-foreground mt-1">
                        {week.startDate} - {week.endDate}
                      </span>
                    </Button>
                  ))}
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </div>

        {/* Right Panel - Week Details */}
        <div className="lg:col-span-3">
          <Card className="h-full">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-2xl flex items-center gap-2">
                    {selectedWeek.title}
                    <div className={`px-3 py-1 rounded-full text-sm border flex items-center gap-2 ${getStatusColor(selectedWeek.status)}`}>
                      {getStatusIcon(selectedWeek.status)}
                      {selectedWeek.status}
                    </div>
                  </CardTitle>
                  <CardDescription className="mt-2 text-base">
                    {selectedWeek.description}
                  </CardDescription>
                </div>
              </div>
              <div className="flex items-center gap-4 text-sm text-muted-foreground mt-4">
                <div className="flex items-center gap-1">
                  <Calendar className="h-4 w-4" />
                  <span>Start: {selectedWeek.startDate}</span>
                </div>
                <div className="flex items-center gap-1">
                  <Calendar className="h-4 w-4" />
                  <span>End: {selectedWeek.endDate}</span>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                <div>
                  <h3 className="text-lg font-semibold mb-3">Week Details</h3>
                  <div className="prose prose-sm max-w-none">
                    <p className="text-muted-foreground leading-relaxed">
                      {selectedWeek.details}
                    </p>
                  </div>
                </div>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6">
                  <Card>
                    <CardHeader className="pb-3">
                      <CardTitle className="text-base">Progress</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-2">
                        {selectedWeek.status === "completed" && (
                          <div className="text-sm text-green-600">✓ All tasks completed</div>
                        )}
                        {selectedWeek.status === "current" && (
                          <div className="text-sm text-blue-600">🔄 In progress</div>
                        )}
                        {selectedWeek.status === "upcoming" && (
                          <div className="text-sm text-gray-600">⏳ Scheduled</div>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                  
                  <Card>
                    <CardHeader className="pb-3">
                      <CardTitle className="text-base">Duration</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="text-sm text-muted-foreground">
                        7 days
                      </div>
                    </CardContent>
                  </Card>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
} 