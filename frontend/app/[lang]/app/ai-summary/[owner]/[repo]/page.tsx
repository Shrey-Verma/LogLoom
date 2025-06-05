"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Calendar, Clock, ArrowLeft, Github, ExternalLink, GitPullRequest, Brain, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useSession } from "@/providers/session-provider";

interface Repository {
  name: string;
  full_name: string;
  description?: string;
  html_url: string;
  private: boolean;
  default_branch: string;
}

interface Statistics {
  total_prs: number;
  open_prs: number;
  merged_prs: number;
  recent_prs_30_days: number;
  total_comments: number;
  total_additions: number;
  total_deletions: number;
}

interface PullRequest {
  number: number;
  title: string;
  state: string;
  created_at: string;
  updated_at: string;
  merged_at: string | null;
  author: string;
  html_url: string;
  comments: number;
  additions: number;
  deletions: number;
  changed_files: number;
}

interface WeekData {
  id: string;
  title: string;
  description: string;
  status: "current" | "upcoming" | "completed";
  startDate: string;
  endDate: string;
  startDateISO: string;
  endDateISO: string;
  details: string;
  aiSummary?: string;
}

interface ProjectData {
  repository: Repository;
  statistics: Statistics;
  recent_prs: PullRequest[];
}

export default function ProjectAISummaryPage() {
  const params = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const session = useSession();
  
  const [selectedWeek, setSelectedWeek] = useState<WeekData | null>(null);
  const [projectData, setProjectData] = useState<ProjectData | null>(null);
  const [loading, setLoading] = useState(true);
  const [aiSummaryLoading, setAiSummaryLoading] = useState(false);

  const owner = params.owner as string;
  const repo = params.repo as string;

  // Generate weeks data based on project activity
  const generateWeeksData = (projectData: ProjectData): WeekData[] => {
    if (!projectData) return [];

    const currentDate = new Date();
    const weeks: WeekData[] = [];

    // Generate 4 weeks of data based on recent PR activity
    for (let i = 0; i < 4; i++) {
      const weekStart = new Date(currentDate);
      weekStart.setDate(currentDate.getDate() - (i * 7));
      // Set to start of day for consistent matching
      weekStart.setHours(0, 0, 0, 0);
      
      const weekEnd = new Date(weekStart);
      weekEnd.setDate(weekStart.getDate() + 6);
      // Set to end of day for consistent matching  
      weekEnd.setHours(23, 59, 59, 999);

      const weekPRs = projectData.recent_prs.filter(pr => {
        const prDate = new Date(pr.created_at);
        return prDate >= weekStart && prDate <= weekEnd;
      });

      const status = i === 0 ? "current" : i === 1 ? "completed" : "upcoming";
      
      weeks.push({
        id: i === 0 ? "current" : `week-${i}`,
        title: i === 0 ? "Current Week" : `Week ${i}`,
        description: `${weekPRs.length} PRs this week`,
        status,
        startDate: weekStart.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }),
        endDate: weekEnd.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }),
        details: `This week had ${weekPRs.length} pull requests. ${weekPRs.filter(pr => pr.state === 'open').length} are still open, ${weekPRs.filter(pr => pr.merged_at).length} were merged. Key contributors: ${[...new Set(weekPRs.map(pr => pr.author))].join(', ')}`,
        aiSummary: undefined,
        startDateISO: weekStart.toISOString(),
        endDateISO: weekEnd.toISOString()
      });
    }

    return weeks;
  };

  const fetchProjectData = async () => {
    try {
      setLoading(true);
      
      const installationId = localStorage.getItem('github_app_installation_id');
      let response;
      
      if (installationId) {        
        const urlWithQuery = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${owner}/${repo}/details?installation_id=${installationId}`;
        response = await fetch(urlWithQuery, {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        });
        
        if (!response.ok) {
          const urlWithPath = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/installation/${installationId}/repositories/${owner}/${repo}/details`;
          response = await fetch(urlWithPath, {
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${session?.access_token}`,
            },
          });
        }
      } else {
        response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${owner}/${repo}/details`, {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        });
      }

      if (response.ok) {
        const data = await response.json();
        setProjectData(data);
        
        const weeks = generateWeeksData(data);
        setSelectedWeek(weeks[0]);
      } else {
        console.error('Failed to fetch project data');
      }
    } catch (error) {
      console.error('Error fetching project data:', error);
    } finally {
      setLoading(false);
    }
  };

  // Check if AI summary exists in database
  const checkExistingSummary = async (week: WeekData) => {
    if (!projectData) return null;
    
    try {
      console.log('🔍 SUPABASE CHECK: Querying database for existing AI summary...');
      console.log(`   Repository: ${projectData.repository.full_name}`);
      console.log(`   Week ID: ${week.id}`);
      console.log(`   Date Range: ${week.startDateISO} to ${week.endDateISO}`);
      
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_BASE_URL}/ai-summary/check?` + 
        `repository_full_name=${encodeURIComponent(projectData.repository.full_name)}&` +
        `week_id=${encodeURIComponent(week.id)}&` +
        `week_start_date=${encodeURIComponent(week.startDateISO)}&` +
        `week_end_date=${encodeURIComponent(week.endDateISO)}`,
        {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        }
      );
      
      if (response.ok) {
        const result = await response.json();
        console.log('📊 SUPABASE RESPONSE:', result);
        
        // Check if summary was found and extract the actual AI summary text
        if (result.status === 'found' && result.ai_summary && result.ai_summary.ai_summary) {
          console.log('✅ SUPABASE HIT: Found existing AI summary in database!');
          console.log(`   Summary ID: ${result.ai_summary.id}`);
          console.log(`   Created: ${result.ai_summary.created_at}`);
          console.log(`   Model: ${result.ai_summary.ai_model || 'unknown'}`);
          console.log(`   Summary length: ${result.ai_summary.ai_summary.length} characters`);
          console.log('🎯 USING CACHED DATA FROM SUPABASE - No API call needed!');
          return result.ai_summary.ai_summary; // Extract the actual summary text
        }
        
        console.log('❌ SUPABASE MISS: No existing AI summary found in database');
        console.log('🚀 Will generate fresh AI summary and save to Supabase...');
        return null;
      } else {
        console.error('🔥 SUPABASE ERROR: Check existing summary failed:', response.status, await response.text());
      }
    } catch (error) {
      console.error('💥 SUPABASE CONNECTION ERROR:', error);
    }
    
    return null;
  };

  const fetchAISummaryForWeek = async (week: WeekData) => {
    if (!projectData || week.aiSummary) return;
    
    try {
      setAiSummaryLoading(true);
      
      console.log('🤖 AI SUMMARY FLOW STARTED');
      console.log(`   Week: ${week.id} (${week.title})`);
      console.log(`   Repository: ${projectData.repository.full_name}`);
      console.log(`   Date range: ${week.startDateISO} to ${week.endDateISO}`);
      
      // First, check if summary already exists in database
      console.log('🔍 STEP 1: Checking Supabase for existing AI summary...');
      const existingSummary = await checkExistingSummary(week);
      if (existingSummary) {
        console.log('🎉 SUPABASE SUCCESS: Loaded existing AI summary from database!');
        console.log('⚡ FAST LOAD: No AI generation required - using cached data');
        week.aiSummary = existingSummary;
        setSelectedWeek({...week});
        return;
      }
      
      console.log('🚀 STEP 2: Fetching detailed PR data for the selected week...');

      const readmeResponse = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${projectData.repository.full_name.split('/')[0]}/${projectData.repository.full_name.split('/')[1]}/readme/process`, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.access_token}`,
        },
      });

      if (!readmeResponse.ok) {
        console.error('ERROR: Failed to fetch readme data:', readmeResponse.status);
        throw new Error(`Failed to fetch readme data: ${readmeResponse.status}`);
      }
      
      const readmeData = await readmeResponse.json();
      
      // Get detailed PR data for the specific week period
      const installationId = localStorage.getItem('github_app_installation_id');
      let detailedPRResponse;
      
      if (installationId) {
        const detailedPRUrl = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${projectData.repository.full_name.split('/')[0]}/${projectData.repository.full_name.split('/')[1]}/prs/detailed?start_date=${encodeURIComponent(week.startDateISO)}&end_date=${encodeURIComponent(week.endDateISO)}&installation_id=${installationId}`;
        
        detailedPRResponse = await fetch(detailedPRUrl, {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        });
      } else {
        const detailedPRUrl = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${projectData.repository.full_name.split('/')[0]}/${projectData.repository.full_name.split('/')[1]}/prs/detailed?start_date=${encodeURIComponent(week.startDateISO)}&end_date=${encodeURIComponent(week.endDateISO)}`;
        
        detailedPRResponse = await fetch(detailedPRUrl, {
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session?.access_token}`,
          },
        });
      }

      if (!detailedPRResponse.ok) {
        console.error('🔥 ERROR: Failed to fetch detailed PR data:', detailedPRResponse.status);
        throw new Error(`Failed to fetch detailed PR data: ${detailedPRResponse.status}`);
      }

      const detailedPRData = await detailedPRResponse.json();
      console.log('✅ DETAILED PR DATA SUCCESS: Fetched comprehensive PR information');
      console.log(`   Found ${detailedPRData.total_prs_found} PRs in this week`);
      console.log(`   Total additions: +${detailedPRData.period_statistics.total_additions}`);
      console.log(`   Total deletions: -${detailedPRData.period_statistics.total_deletions}`);
      console.log(`   Files changed: ${detailedPRData.period_statistics.total_files_changed}`);
      
      // Check if we found any PRs, if not, fallback to commit data
      let enhancedSummaryData;
      if (detailedPRData.total_prs_found === 0) {
        console.log('📝 NO PRS FOUND: Falling back to commit analysis for this week...');
        
        // Fetch detailed commit data as fallback
        let detailedCommitResponse;
        if (installationId) {
          const detailedCommitUrl = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${projectData.repository.full_name.split('/')[0]}/${projectData.repository.full_name.split('/')[1]}/commits/detailed?start_date=${encodeURIComponent(week.startDateISO)}&end_date=${encodeURIComponent(week.endDateISO)}&installation_id=${installationId}`;
          
          detailedCommitResponse = await fetch(detailedCommitUrl, {
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${session?.access_token}`,
            },
          });
        } else {
          const detailedCommitUrl = `${process.env.NEXT_PUBLIC_BASE_URL}/github/app/repositories/${projectData.repository.full_name.split('/')[0]}/${projectData.repository.full_name.split('/')[1]}/commits/detailed?start_date=${encodeURIComponent(week.startDateISO)}&end_date=${encodeURIComponent(week.endDateISO)}`;
          
          detailedCommitResponse = await fetch(detailedCommitUrl, {
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${session?.access_token}`,
            },
          });
        }

        if (!detailedCommitResponse.ok) {
          console.error('🔥 ERROR: Failed to fetch detailed commit data:', detailedCommitResponse.status);
          throw new Error(`Failed to fetch detailed commit data: ${detailedCommitResponse.status}`);
        }

        const detailedCommitData = await detailedCommitResponse.json();
        console.log('✅ DETAILED COMMIT DATA SUCCESS: Fetched comprehensive commit information');
        console.log(`   Found ${detailedCommitData.total_commits_found} commits in this week`);
        console.log(`   Total additions: +${detailedCommitData.period_statistics.total_additions}`);
        console.log(`   Total deletions: -${detailedCommitData.period_statistics.total_deletions}`);
        console.log(`   Files changed: ${detailedCommitData.period_statistics.total_files_changed}`);
        console.log(`   Authors: ${detailedCommitData.period_statistics.authors?.join(', ') || 'None'}`);
        
        console.log('🚀 STEP 3: Generating enhanced AI summary with detailed commit data...');
        
        // Prepare enhanced data for AI summary using commits
        enhancedSummaryData = {
          readme: readmeData,
          repository: detailedCommitData.repository,
          period_statistics: detailedCommitData.period_statistics,
          week_data: {
            title: week.title,
            start_date: week.startDateISO,
            end_date: week.endDateISO,
            description: week.description,
            details: week.details
          },
          commits: detailedCommitData.commits,
          context: {
            week_id: week.id,
            week_status: week.status,
            analysis_type: "detailed_weekly_commit_summary",
            total_commits_in_period: detailedCommitData.total_commits_found,
            fallback_reason: "no_prs_found"
          }
        };
      } else {
        console.log('🚀 STEP 3: Generating enhanced AI summary with detailed PR data...');
        
        // Prepare enhanced data for AI summary using PRs
        enhancedSummaryData = {
          repository: detailedPRData.repository,
          period_statistics: detailedPRData.period_statistics,
          week_data: {
            title: week.title,
            start_date: week.startDateISO,
            end_date: week.endDateISO,
            description: week.description,
            details: week.details
          },
          detailed_prs: detailedPRData.pull_requests,
          context: {
            week_id: week.id,
            week_status: week.status,
            analysis_type: "detailed_weekly_summary",
            total_prs_in_period: detailedPRData.total_prs_found
          }
        };
      }
      
      console.log('🧠 AI GENERATION: Calling OpenAI API with enhanced data and code diffs...');
      
      // DEBUG: Log the data being sent to AI API
      console.log('📤 DEBUG: Data being sent to AI API:');
      console.log('   Repository:', enhancedSummaryData.repository?.full_name || 'unknown');
      console.log('   Analysis type:', enhancedSummaryData.context?.analysis_type);
      console.log('   Period:', enhancedSummaryData.week_data?.start_date, 'to', enhancedSummaryData.week_data?.end_date);
      console.log('   Data source:', enhancedSummaryData.detailed_prs ? 'pull_requests' : 'commits');
      console.log('   Items to analyze:', enhancedSummaryData.detailed_prs?.length || enhancedSummaryData.commits?.length || 0);
      console.log('   Period stats:', JSON.stringify(enhancedSummaryData.period_statistics, null, 2));
      
      const response = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/ai-summary`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.access_token}`,
        },
        body: JSON.stringify(enhancedSummaryData)
      });
      
      // DEBUG: Log the raw response
      console.log('📥 DEBUG: AI API Response Status:', response.status);
      console.log('📥 DEBUG: AI API Response Headers:', Object.fromEntries(response.headers.entries()));
      
      if (response.ok) {
        const aiSummary = await response.json();
        
        // DEBUG: Log the complete AI response structure
        console.log('📥 DEBUG: Complete AI API Response Structure:');
        console.log('   Full response keys:', Object.keys(aiSummary));
        console.log('   ai_summary field exists:', 'ai_summary' in aiSummary);
        console.log('   ai_summary value type:', typeof aiSummary.ai_summary);
        console.log('   ai_summary length:', aiSummary.ai_summary?.length || 0);
        console.log('   Complete response:', JSON.stringify(aiSummary, null, 2));
        
        // Check if the response indicates an error
        if (aiSummary.status === 'error') {
          console.error('🔥 AI API RETURNED ERROR:', aiSummary.error);
          
          // Handle specific error types
          if (aiSummary.error && aiSummary.error.includes('context_length_exceeded')) {
            console.error('📏 TOKEN LIMIT EXCEEDED: The data is too large for the AI model');
            week.aiSummary = "⚠️ **Analysis Too Large**\n\nThis week had extensive code changes that exceed the AI model's token limit. Here's a summary of the key metrics:\n\n" +
              `- **${enhancedSummaryData.period_statistics.total_commits || 0} commits** with significant changes\n` +
              `- **+${enhancedSummaryData.period_statistics.total_additions || 0} additions**, **-${enhancedSummaryData.period_statistics.total_deletions || 0} deletions**\n` +
              `- **${enhancedSummaryData.period_statistics.total_files_changed || 0} files** modified\n` +
              `- **Contributors**: ${enhancedSummaryData.period_statistics.authors?.join(', ') || 'Unknown'}\n\n` +
              "The changes were too extensive for detailed AI analysis. Consider viewing individual commits for more details.";
          } else {
            week.aiSummary = `❌ **AI Analysis Failed**\n\nError: ${aiSummary.error}\n\nPlease try again later or contact support if the issue persists.`;
          }
          
          setSelectedWeek({...week});
          return;
        }
        
        // Normal success case - extract the AI summary
        const summaryText = aiSummary.ai_summary || "AI summary generated successfully.";
        console.log('✅ AI GENERATION SUCCESS: Enhanced summary created with detailed analysis!');
        console.log(`   Summary length: ${summaryText.length} characters`);
        console.log(`   Model used: ${aiSummary.model || 'unknown'}`);
        console.log(`   Token usage: ${JSON.stringify(aiSummary.token_usage || {})}`);
        
        // Update the week with the AI summary
        week.aiSummary = summaryText;
        setSelectedWeek({...week});
        
        // Save to database with enhanced metadata
        console.log('💾 STEP 4: Saving enhanced AI summary to Supabase...');
        try {
          const saveData = {
            repository_owner: projectData.repository.full_name.split('/')[0],
            repository_name: projectData.repository.full_name.split('/')[1],
            repository_full_name: projectData.repository.full_name,
            week_id: week.id,
            week_title: week.title,
            week_start_date: week.startDateISO,
            week_end_date: week.endDateISO,
            week_status: week.status,
            ai_summary: summaryText,
            ai_model: aiSummary.model || 'unknown',
            project_statistics: {
              // Enhanced period-specific statistics (works for both PR and commit data)
              period_total_prs: enhancedSummaryData.period_statistics.total_prs || 0,
              period_open_prs: enhancedSummaryData.period_statistics.open_prs || 0,
              period_merged_prs: enhancedSummaryData.period_statistics.merged_prs || 0,
              period_closed_prs: enhancedSummaryData.period_statistics.closed_prs || 0,
              period_draft_prs: enhancedSummaryData.period_statistics.draft_prs || 0,
              period_total_commits: enhancedSummaryData.period_statistics.total_commits || 0,
              period_total_additions: enhancedSummaryData.period_statistics.total_additions || 0,
              period_total_deletions: enhancedSummaryData.period_statistics.total_deletions || 0,
              period_total_files_changed: enhancedSummaryData.period_statistics.total_files_changed || 0,
              period_total_comments: enhancedSummaryData.period_statistics.total_comments || 0,
              period_total_review_comments: enhancedSummaryData.period_statistics.total_review_comments || 0,
              period_unique_authors: enhancedSummaryData.period_statistics.unique_authors || 0,
              // Keep original project statistics for context
              project_total_prs: projectData.statistics.total_prs,
              project_open_prs: projectData.statistics.open_prs,
              project_merged_prs: projectData.statistics.merged_prs,
              project_recent_prs_30_days: projectData.statistics.recent_prs_30_days,
              project_total_comments: projectData.statistics.total_comments,
              project_total_additions: projectData.statistics.total_additions,
              project_total_deletions: projectData.statistics.total_deletions
            },
            generated_at: new Date().toISOString(),
            metadata: {
              week_description: week.description,
              week_details: week.details,
              analysis_type: enhancedSummaryData.context.analysis_type,
              data_source: enhancedSummaryData.detailed_prs ? "pull_requests" : "commits",
              prs_analyzed: enhancedSummaryData.context.total_prs_in_period || 0,
              commits_analyzed: enhancedSummaryData.context.total_commits_in_period || 0,
              has_code_diffs: true,
              has_pr_comments: enhancedSummaryData.detailed_prs ? enhancedSummaryData.detailed_prs.some((pr: any) => pr.comments && pr.comments.length > 0) : false,
              fallback_reason: enhancedSummaryData.context.fallback_reason || null,
              token_usage: aiSummary.token_usage || {},
              date_range: enhancedSummaryData.period_statistics.date_range
            }
          };

          const saveResponse = await fetch(`${process.env.NEXT_PUBLIC_BASE_URL}/ai-summary/save`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${session?.access_token}`,
            },
            body: JSON.stringify(saveData)
          });

          if (!saveResponse.ok) {
            const errorText = await saveResponse.text();
            console.error('🔥 SUPABASE SAVE ERROR: Failed to save enhanced AI summary to database:', errorText);
          } else {
            const saveResult = await saveResponse.json();
            console.log('✅ SUPABASE SAVE SUCCESS: Enhanced AI summary saved to database!');
            console.log(`   Saved with ID: ${saveResult.id}`);
            console.log('🔄 Next time this week is selected, it will load from Supabase cache');
          }
        } catch (saveError) {
          console.error('💥 SUPABASE SAVE ERROR:', saveError);
          // Don't fail the whole operation if database save fails
        }
        
      } else {
        const errorText = await response.text();
        console.error('🔥 AI GENERATION ERROR:', response.status, errorText);
        
        // DEBUG: Additional error details
        console.error('🔥 DEBUG: AI API Error Details:');
        console.error('   Status:', response.status);
        console.error('   Status Text:', response.statusText);
        console.error('   Headers:', Object.fromEntries(response.headers.entries()));
        console.error('   Error Body:', errorText);
        
        // Try to parse error as JSON if possible
        try {
          const errorJson = JSON.parse(errorText);
          console.error('   Parsed Error:', JSON.stringify(errorJson, null, 2));
        } catch (e) {
          console.error('   Raw Error Text:', errorText);
        }
        
        week.aiSummary = "Failed to generate AI summary. Please try again later.";
        setSelectedWeek({...week});
      }
    } catch (error) {
      console.error('💥 CRITICAL ERROR in enhanced AI summary flow:', error);
      week.aiSummary = "Error generating AI summary. Please check your connection and try again.";
      setSelectedWeek({...week});
    } finally {
      setAiSummaryLoading(false);
      console.log('🏁 ENHANCED AI SUMMARY FLOW COMPLETED');
    }
  };

  // Auto-generate AI summary when week is selected
  useEffect(() => {
    if (selectedWeek && projectData && !selectedWeek.aiSummary && !aiSummaryLoading) {
      fetchAISummaryForWeek(selectedWeek);
    }
  }, [selectedWeek, projectData]);

  const handleWeekSelection = (week: WeekData) => {
    setSelectedWeek(week);
    // AI summary will be automatically generated by the useEffect above
  };

  useEffect(() => {
    fetchProjectData();
  }, [owner, repo, session?.access_token]);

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

  if (loading) {
    return (
      <div className="container mx-auto py-10">
        <div className="mb-8">
          <Button 
            variant="ghost" 
            onClick={() => router.push(`/en/app/repositories/${owner}/${repo}`)}
            className="mb-4"
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back to Project
          </Button>
          <h1 className="text-3xl font-bold">Loading AI Summary...</h1>
        </div>
      </div>
    );
  }

  if (!projectData || !selectedWeek) {
    return (
      <div className="container mx-auto py-10">
        <div className="mb-8">
          <Button 
            variant="ghost" 
            onClick={() => router.push(`/en/app/repositories/${owner}/${repo}`)}
            className="mb-4"
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back to Project
          </Button>
          <h1 className="text-3xl font-bold">Project not found</h1>
        </div>
      </div>
    );
  }

  const weeksData = generateWeeksData(projectData);

  return (
    <div className="container mx-auto py-10">
      <div className="mb-8">
        <Button 
          variant="ghost" 
          onClick={() => router.push(`/en/app/repositories/${owner}/${repo}`)}
          className="mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Project
        </Button>
        
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2 flex items-center gap-2">
              <Brain className="h-8 w-8 text-purple-600" />
              AI Summary - {projectData.repository.name}
            </h1>
            <p className="text-muted-foreground mt-2">
              AI-powered insights for {projectData.repository.full_name}
            </p>
          </div>
          
          <Button 
            variant="outline"
            onClick={() => window.open(projectData.repository.html_url, '_blank')}
          >
            <ExternalLink className="h-4 w-4 mr-2" />
            View on GitHub
          </Button>
        </div>
      </div>

      {/* Project Stats Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-blue-600">{projectData.statistics.total_prs}</p>
                <p className="text-sm text-gray-600">Total PRs</p>
              </div>
              <GitPullRequest className="h-6 w-6 text-blue-500" />
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-green-600">{projectData.statistics.open_prs}</p>
                <p className="text-sm text-gray-600">Open PRs</p>
              </div>
              <div className="h-6 w-6 bg-green-100 rounded-full flex items-center justify-center">
                <span className="text-green-600 font-bold text-xs">O</span>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-purple-600">{projectData.statistics.merged_prs}</p>
                <p className="text-sm text-gray-600">Merged PRs</p>
              </div>
              <div className="h-6 w-6 bg-purple-100 rounded-full flex items-center justify-center">
                <span className="text-purple-600 font-bold text-xs">M</span>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-2xl font-bold text-orange-600">{projectData.statistics.recent_prs_30_days}</p>
                <p className="text-sm text-gray-600">Last 30 days</p>
              </div>
              <Calendar className="h-6 w-6 text-orange-500" />
            </div>
          </CardContent>
        </Card>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[600px]">
        {/* Left Sidebar - Week Navigation */}
        <div className="lg:col-span-1">
          <Card className="h-full">
            <CardHeader>
              <CardTitle className="text-lg">Time Periods</CardTitle>
              <CardDescription>Select a period to view AI insights</CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[480px]">
                <div className="p-4 space-y-2">
                  {weeksData.map((week) => (
                    <Button
                      key={week.id}
                      variant={selectedWeek.id === week.id ? "default" : "ghost"}
                      className="w-full justify-start h-auto p-3 flex-col items-start"
                      onClick={() => handleWeekSelection(week)}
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
                {aiSummaryLoading && (
                  <div className="flex items-center gap-2 text-purple-600">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span className="text-sm">Analyzing pull requests and commits for this week...</span>
                  </div>
                )}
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
                  <h3 className="text-lg font-semibold mb-3">Period Overview</h3>
                  <div className="prose prose-sm max-w-none">
                    <p className="text-muted-foreground leading-relaxed">
                      {selectedWeek.details}
                    </p>
                  </div>
                </div>

                {/* AI Summary Section */}
                <div>
                  <h3 className="text-lg font-semibold mb-3 flex items-center gap-2">
                    <Brain className="h-5 w-5 text-purple-600" />
                    AI-Generated Insights
                  </h3>
                  
                  {aiSummaryLoading ? (
                    <div className="bg-gradient-to-r from-purple-50 to-blue-50 p-6 rounded-lg border">
                      <div className="flex items-center justify-center space-x-2">
                        <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
                        <span className="text-gray-600">Analyzing pull requests and commits for this week...</span>
                      </div>
                      <div className="mt-4 space-y-2">
                        <div className="text-xs text-center text-gray-500 mb-2">Analyzing pull requests and commits for this week...</div>
                        <div className="h-3 bg-gray-200 rounded-full animate-pulse"></div>
                        <div className="h-3 bg-gray-200 rounded-full animate-pulse w-3/4"></div>
                        <div className="h-3 bg-gray-200 rounded-full animate-pulse w-1/2"></div>
                      </div>
                      <div className="mt-4 text-xs text-center text-gray-500">
                        🔍 Fetching code changes and diffs from PRs or commits<br/>
                        🧠 Generating comprehensive AI analysis
                      </div>
                    </div>
                  ) : selectedWeek.aiSummary ? (
                    <div className="prose prose-sm max-w-none bg-gradient-to-r from-purple-50 to-blue-50 p-4 rounded-lg border">
                      <ReactMarkdown 
                        remarkPlugins={[remarkGfm]}
                        components={{
                          h1: ({children}) => <h1 className="text-xl font-semibold text-gray-900 mb-4 mt-6 first:mt-0">{children}</h1>,
                          h2: ({children}) => <h2 className="text-lg font-semibold text-gray-900 mb-3 mt-5 first:mt-0">{children}</h2>,
                          h3: ({children}) => <h3 className="text-base font-semibold text-gray-900 mb-2 mt-4 first:mt-0">{children}</h3>,
                          p: ({children}) => <p className="text-gray-700 leading-relaxed mb-3 last:mb-0">{children}</p>,
                          ul: ({children}) => <ul className="list-disc list-inside space-y-1 my-3 text-gray-700">{children}</ul>,
                          ol: ({children}) => <ol className="list-decimal list-inside space-y-1 my-3 text-gray-700">{children}</ol>,
                          li: ({children}) => <li className="text-gray-700 leading-relaxed">{children}</li>,
                          strong: ({children}) => <strong className="font-semibold text-gray-900">{children}</strong>,
                          em: ({children}) => <em className="italic text-gray-800">{children}</em>,
                          code: ({children}) => <code className="bg-white/70 text-gray-800 px-1.5 py-0.5 rounded text-sm font-mono border">{children}</code>,
                          pre: ({children}) => <pre className="bg-white/70 p-3 rounded-lg overflow-x-auto my-3 border">{children}</pre>,
                          blockquote: ({children}) => <blockquote className="border-l-4 border-purple-300 pl-4 italic text-gray-700 my-3">{children}</blockquote>,
                        }}
                      >
                        {selectedWeek.aiSummary}
                      </ReactMarkdown>
                    </div>
                  ) : (
                    <div className="bg-gradient-to-r from-purple-50 to-blue-50 p-6 rounded-lg border">
                      <div className="flex items-center justify-center space-x-2 text-gray-500">
                        <Brain className="h-6 w-6" />
                        <span>Select a time period to view AI insights</span>
                      </div>
                    </div>
                  )}
                </div>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6">
                  <Card>
                    <CardHeader className="pb-3">
                      <CardTitle className="text-base">Progress</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-2">
                        {selectedWeek.status === "completed" && (
                          <div className="text-sm text-green-600">✓ Period completed</div>
                        )}
                        {selectedWeek.status === "current" && (
                          <div className="text-sm text-blue-600">🔄 Current period</div>
                        )}
                        {selectedWeek.status === "upcoming" && (
                          <div className="text-sm text-gray-600">⏳ Upcoming period</div>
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