export interface CodeDiffFile {
  sha: string
  filename: string
  status: string // added, removed, modified, renamed
  additions: number
  deletions: number
  changes: number
  blob_url: string
  raw_url: string
  contents_url: string
  patch?: string
  previous_filename?: string
}

export interface CodeDiffHunk {
  start_line: number
  end_line: number
  lines: string[]
}

export interface PullRequestResponse {
  number: number
  title: string
  state: string
  created_at: string
  updated_at: string
  merged_at?: string
  html_url: string
  author: string
  author_avatar_url: string
  author_html_url: string
  body?: string
  draft: boolean
  merged: boolean
  mergeable?: boolean
  comments: number
  review_comments: number
  commits: number
  additions: number
  deletions: number
  changed_files: number
}

export interface CodeDiffResponse {
  pr_number: number
  total_files_changed: number
  total_additions: number
  total_deletions: number
  files: CodeDiffFile[]
  processing_info: {
    file_count: number
    processing_method: string
    small_pr_threshold: number
    chunk_size: number
    timestamp: string
  }
}

export interface PullRequestDiff {
  pr_number: number
  pr_title: string
  pr_state: string
  pr_created_at: string
  pr_updated_at: string
  pr_merged_at?: string
  pr_author: string
  pr_html_url: string
  total_files_changed: number
  total_additions: number
  total_deletions: number
  files: CodeDiffFile[]
}

export interface CodeDiffFilters {
  state?: string // open, closed, all
  author?: string
  file_extension?: string // .py, .js, etc.
  min_additions?: number
  min_deletions?: number
  date_from?: string
  date_to?: string
}

export interface PaginationInfo {
  page: number
  per_page: number
  total_count: number
  total_pages: number
  has_next: boolean
  has_previous: boolean
}

export interface PaginatedCodeDiffsResponse {
  pull_requests: PullRequestDiff[]
  pagination: PaginationInfo
  total_count: number
  page: number
  per_page: number
  has_next: boolean
  has_previous: boolean
}

export interface ProcessingInfo {
  file_count: number
  processing_method: string
  small_pr_threshold: number
  chunk_size: number
  timestamp: string
} 