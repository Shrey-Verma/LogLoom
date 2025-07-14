import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'
import { match } from '@formatjs/intl-localematcher'
import Negotiator from 'negotiator'

import { i18n } from './i18n-config'
import { updateSession } from './utils/supabase/middleware'
import { addContentSecurityPolicyToRes } from './utils/middleware/csp'

// Get the preferred locale from the request
function getLocale(request: NextRequest): string | undefined {
  // First check if locale is in URL
  const pathname = request.nextUrl.pathname
  const pathnameIsMissingLocale = i18n.locales.every(
    (locale) => !pathname.startsWith(`/${locale}/`) && pathname !== `/${locale}`
  )

  if (pathnameIsMissingLocale) {
    // Get locale from Accept-Language header
    const headers = {
      'accept-language': request.headers.get('accept-language') ?? 'en-US,en;q=0.5'
    }
    const languages = new Negotiator({ headers }).languages()
    
    try {
      return match(languages, i18n.locales, i18n.defaultLocale)
    } catch {
      return i18n.defaultLocale
    }
  }

  return undefined
}

// Check if the current path is a protected route
function isProtectedRoute(pathname: string): boolean {
  // Remove locale prefix for checking
  const pathWithoutLocale = pathname.replace(/^\/[a-z]{2}/, '') || '/'
  
  const protectedPaths = [
    '/app',
    '/settings'
  ]
  
  return protectedPaths.some(path => pathWithoutLocale.startsWith(path))
}

// Check if the current path is an auth route
function isAuthRoute(pathname: string): boolean {
  // Remove locale prefix for checking
  const pathWithoutLocale = pathname.replace(/^\/[a-z]{2}/, '') || '/'
  
  const authPaths = [
    '/signin',
    '/signup',
    '/signout'
  ]
  
  return authPaths.some(path => pathWithoutLocale.startsWith(path))
}

// Check if the current path is a public API route
function isPublicApiRoute(pathname: string): boolean {
  const publicApiPaths = [
    '/api/auth',
    '/api/github/webhook'
  ]
  
  return publicApiPaths.some(path => pathname.startsWith(path))
}

export async function middleware(request: NextRequest) {
  const pathname = request.nextUrl.pathname
  
  // Skip middleware for static files and Next.js internal routes
  if (
    pathname.startsWith('/_next') ||
    pathname.startsWith('/api') ||
    pathname.startsWith('/static') ||
    pathname.includes('.') ||
    isPublicApiRoute(pathname)
  ) {
    return NextResponse.next()
  }

  // Handle internationalization
  const locale = getLocale(request)
  
  if (locale) {
    // Redirect to localized URL
    const url = new URL(`/${locale}${pathname}`, request.url)
    return NextResponse.redirect(url)
  }

  // Create response
  let response = NextResponse.next()

  // Update Supabase session
  response = await updateSession(request, response)

  // Add security headers
  response = addContentSecurityPolicyToRes(response)

  // Handle authentication logic
  const isProtected = isProtectedRoute(pathname)
  const isAuth = isAuthRoute(pathname)
  
  if (isProtected || isAuth) {
    // Check if user is authenticated by looking for session cookies
    const hasSession = request.cookies.has('sb-access-token') || 
                      request.cookies.has('supabase-auth-token') ||
                      request.cookies.getAll().some(cookie => 
                        cookie.name.includes('supabase') || cookie.name.includes('sb-')
                      )

    if (isProtected && !hasSession) {
      // Redirect to signin for protected routes
      const signInUrl = new URL('/signin', request.url)
      signInUrl.searchParams.set('redirectTo', pathname)
      return NextResponse.redirect(signInUrl)
    }

    if (isAuth && hasSession) {
      // Redirect authenticated users away from auth pages
      const redirectTo = request.nextUrl.searchParams.get('redirectTo')
      const redirectUrl = new URL(redirectTo || '/app', request.url)
      return NextResponse.redirect(redirectUrl)
    }
  }

  // Add additional security headers
  response.headers.set('X-Content-Type-Options', 'nosniff')
  response.headers.set('X-DNS-Prefetch-Control', 'off')
  response.headers.set('X-Download-Options', 'noopen')
  response.headers.set('X-Frame-Options', 'DENY')
  response.headers.set('X-Permitted-Cross-Domain-Policies', 'none')
  response.headers.set('X-XSS-Protection', '1; mode=block')
  response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin')

  return response
}

export const config = {
  matcher: [
    /*
     * Match all request paths except:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - sitemap.xml, robots.txt (SEO files)
     * - public folder files
     */
    '/((?!_next/static|_next/image|favicon.ico|sitemap.xml|robots.txt|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)',
  ],
} 