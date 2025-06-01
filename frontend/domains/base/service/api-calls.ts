import { env } from '@/env.mjs'
import { APIError } from '@/domains/base/service/http-errors'
import { ContentType, HTTPHeaders, HTTPStatusCode } from '@/domains/base/constants/http'
import { Session } from '@supabase/supabase-js'
export enum ResponseType {
  JSON = 'json',
  BLOB = 'blob',
  TEXT = 'text',
}

type BaseOptions = {
  silent?: boolean
  keepalive?: boolean
  bodyStringify?: boolean
  automaticallySetContentType?: boolean
  alternativeBaseUrl?: string
  responseType?: ResponseType
  forcePublic?: boolean  
}

type IOtherOptions = BaseOptions

// Improved type for query parameters - more specific than 'any'
type QueryParamValue = string | number | boolean | null | undefined
type QueryParams = Record<string, QueryParamValue | QueryParamValue[]>


type FetchOptionType = Omit<RequestInit, 'body'> & {
  queryParams?: QueryParams
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  body?:  BodyInit | Record<string, any> | null
  session?: Session | null
}

function redactSensitiveHeaders(headers: HeadersInit) {
  return Object.fromEntries(
    Object.entries(headers).map(([key, value]) => [
      key,
      key.toLowerCase() === 'authorization' ? '[REDACTED]' : value,
    ]),
  )
}

const baseFetch = async <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: IOtherOptions = {},
): Promise<T> => {
  
  const {
    silent = false,
    forcePublic = false,
    keepalive = false,
    bodyStringify = true,
    automaticallySetContentType = false,
    alternativeBaseUrl,
    responseType = 'json',
  } = otherOptions

  const { queryParams, body } = options

  const baseUrl = alternativeBaseUrl || env.NEXT_PUBLIC_BASE_URL

  // Use injected session instead of passed session
  const session = forcePublic ? null : options.session
  const isPublic = forcePublic || !session

  // Properly typed headers object
  const headers: Record<string, string> = {}

  // Convert HeadersInit to Record<string, string>
  if (options.headers) {
    if (options.headers instanceof Headers) {
      options.headers.forEach((value, key) => {
        headers[key] = value
      })
    } else if (Array.isArray(options.headers)) {
      options.headers.forEach(([key, value]) => {
        headers[key] = value
      })
    } else {
      Object.assign(headers, options.headers)
    }
  }

  if (!isPublic && session?.access_token) {
    headers[HTTPHeaders.AUTHORIZATION] = `Bearer ${session.access_token}`
  }

  if (body && bodyStringify) {
    options.body = JSON.stringify(body)
  }

  if (!automaticallySetContentType) {
    headers[HTTPHeaders.CONTENT_TYPE] = ContentType.APPLICATION_JSON
  }

  const urlWithQueryParams =
    `${baseUrl}${url}` +
    (queryParams ? `?${new URLSearchParams(queryParams as Record<string, string>).toString()}` : '')

  try {
    const res = await fetch(urlWithQueryParams, {
      ...(options as RequestInit),
      headers,
      keepalive,
    })

    if (!res?.ok) {
      const errorData = await res.json().catch(async () => {
        // Fallback to text if JSON parse fails
        const textContent = await res.text().catch(() => '')
        return {
          rawResponse: textContent,
          contentType: res.headers.get('content-type'),
        }
      })
      console.log('errorData', errorData)
      throw new APIError({
        message:
          errorData.message ||
          errorData.error ||
          errorData.detail ||
          `Error ${res.status}: ${res.statusText}`,
        status: res.status,
        statusText: res.statusText,
        data: errorData,
        request: {
          url: urlWithQueryParams,
          method: options.method || 'GET',
          headers: redactSensitiveHeaders(headers),
          body: body ? '[REDACTED]' : undefined,
        },
        timestamp: new Date().toISOString(),
      })
    }

    // Handle 204 No Content
    if (res.status === HTTPStatusCode.HTTP_204_NO_CONTENT) {
      return { result: 'success' } as T
    }

    switch (responseType) {
      case ResponseType.BLOB:
        return res as unknown as T
      case ResponseType.TEXT:
        return (await res.text()) as unknown as T
      case ResponseType.JSON:
      default:
        return await res.json()
    }
  } catch (error) {
    if (!silent) {
      console.error('API Request Failed:', {
        url: urlWithQueryParams,
        method: options.method || 'GET',
        error,
      })
    }
    if (error instanceof APIError) {
      throw error
    }
    // Wrap unknown errors in APIError
    throw new APIError({
      status: HTTPStatusCode.HTTP_500_INTERNAL_SERVER_ERROR,
      statusText: 'Internal Server Error',
      message:
        error instanceof Error ? error.message : 'Unknown error occurred',
      data: {
        originalError:
          error instanceof Error
            ? {
                name: error.name,
                message: error.message,
                stack:
                  process.env.NODE_ENV === 'development'
                    ? error.stack
                    : undefined,
              }
            : error,
      },
      request: {
        url: urlWithQueryParams,
        method: options.method || 'GET',
        headers: redactSensitiveHeaders(headers),
      },
      timestamp: new Date().toISOString(),
    })
  }
}

export const request = <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: IOtherOptions,
) => {
  return baseFetch<T>(url, options, otherOptions)
}

export const get = <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: BaseOptions = {},
) => {
  return request<T>(url, { ...options, method: 'GET' }, otherOptions)
}

export const getPublic = <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: BaseOptions = {},
) => {
  return get<T>(url, options, { ...otherOptions, forcePublic: true })
}

export const post = <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: IOtherOptions = {},
) => {
  return request<T>(url, { ...options, method: 'POST' }, otherOptions)
}

export const del = <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: IOtherOptions,
) => {
  return request<T>(url, { ...options, method: 'DELETE' }, otherOptions)
}

export const patch = <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: IOtherOptions,
) => {
  return request<T>(url, { ...options, method: 'PATCH' }, otherOptions)
}

export const put = <T>(
  url: string,
  options: FetchOptionType = {},
  otherOptions: IOtherOptions,
) => {
  return request<T>(url, { ...options, method: 'PUT' }, otherOptions)
}

export const addApiKey = (apiKey: string): Record<string, string> => ({
  'X-Api-Key': apiKey,
})

export const addBearerApiKey = (apiKey: string): Record<string, string> => ({
  Authorization: `Bearer ${apiKey}`,
})
