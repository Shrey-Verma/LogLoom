interface RequestDetails {
    url: string
    method: string
    headers: Record<string, string>
    body?: unknown
  }
  
  interface APIErrorParams {
    message: string
    status: number
    statusText: string
    data?: unknown
    request?: RequestDetails
    timestamp?: string
  }
  
  export class APIError extends Error {
    readonly status: number
    readonly statusText: string
    readonly data?: unknown
    readonly request?: RequestDetails
    readonly timestamp: string
  
    constructor(params: APIErrorParams) {
      super(params.message)
      this.name = 'APIError'
      this.status = params.status
      this.statusText = params.statusText
      this.data = params.data
      this.request = params.request
      this.timestamp = params.timestamp ?? new Date().toISOString()
    }
  
    toJSON() {
      return {
        name: this.name,
        message: this.message,
        status: this.status,
        statusText: this.statusText,
        data: this.data,
        request: this.request,
        timestamp: this.timestamp,
      } as const
    }
  }
  