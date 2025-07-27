import { get, ResponseType } from '@/domains/base/service/api-calls'
import { Session } from '@supabase/supabase-js'
import {
  CodeDiffResponse,
  PaginatedCodeDiffsResponse,
  PullRequestResponse,
  CodeDiffFilters,
  PullRequestDiff
} from './types'

export class CodeDiffsService {
  private session: Session | null

  constructor(session: Session | null) {
    this.session = session
  }

  /**
   * Get paginated code diffs for a repository
   */
  async getPaginatedCodeDiffs(
    owner: string,
    repo: string,
    page: number = 1,
    perPage: number = 10,
    filters?: CodeDiffFilters
  ): Promise<PaginatedCodeDiffsResponse> {
    const queryParams: Record<string, string | number> = {
      page,
      per_page: perPage,
    }

    if (filters) {
      if (filters.state) queryParams.state = filters.state
      if (filters.author) queryParams.author = filters.author
      if (filters.file_extension) queryParams.file_extension = filters.file_extension
      if (filters.min_additions) queryParams.min_additions = filters.min_additions
      if (filters.min_deletions) queryParams.min_deletions = filters.min_deletions
    }

    return get<PaginatedCodeDiffsResponse>(
      `/code-diffs/${owner}/${repo}/diffs`,
      { queryParams, session: this.session },
      {}
    )
  }

  /**
   * Get pull request data without code diffs
   */
  async getPullRequestData(
    owner: string,
    repo: string,
    prNumber: number
  ): Promise<PullRequestResponse> {
    return get<PullRequestResponse>(
      `/code-diffs/${owner}/${repo}/pull-requests/${prNumber}`,
      { session: this.session },
      {}
    )
  }

  /**
   * Get code diffs for a specific pull request
   */
  async getCodeDiffsForPR(
    owner: string,
    repo: string,
    prNumber: number
  ): Promise<CodeDiffResponse> {
    return get<CodeDiffResponse>(
      `/code-diffs/${owner}/${repo}/pull-requests/${prNumber}/diffs`,
      { session: this.session },
      {}
    )
  }

  /**
   * Get detailed code diff for a specific pull request (combines PR data and diffs)
   */
  async getSinglePRDiff(
    owner: string,
    repo: string,
    prNumber: number
  ): Promise<{ data: PullRequestDiff; processing_info: any; timestamp: string }> {
    return get<{ data: PullRequestDiff; processing_info: any; timestamp: string }>(
      `/code-diffs/${owner}/${repo}/diffs/${prNumber}`,
      { session: this.session },
      {}
    )
  }

  /**
   * Export code diffs for a repository
   */
  async exportCodeDiffs(
    owner: string,
    repo: string,
    format: 'json' | 'csv' = 'json'
  ): Promise<Blob> {
    return get<Blob>(
      `/code-diffs/${owner}/${repo}/diffs/export`,
      { queryParams: { format }, session: this.session },
      { responseType: ResponseType.BLOB }
    )
  }
}

// Factory function to create service instance
export const createCodeDiffsService = (session: Session | null) => {
  return new CodeDiffsService(session)
} 