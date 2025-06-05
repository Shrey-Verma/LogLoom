import { i18n } from "./i18n-config";
import Negotiator from "negotiator";
import { match as matchLocale } from "@formatjs/intl-localematcher";
import { NextRequest, NextResponse } from 'next/server'

import { ROUTES } from '@/lib/routes'
import { addContentSecurityPolicyToRes } from '@/utils/middleware/csp'
import { createClient, updateSession } from '@/utils/supabase/middleware'
import { getUser } from "@/domains/user/user-service";

const authRequiredRoutes = [
  '/app*',
  '/settings*',
  '/profile',
  '/admin',
  '/billing',  
]

const authRequiredRouteRegexes = authRequiredRoutes.map(
  (pattern) => new RegExp(pattern),
)

// Add app router new routes
const appRouterRoutes = [
  '/privacy',
  '/terms',
]

async function authenticateRes(
  req: NextRequest,
  res: NextResponse,
): Promise<NextResponse> {
  // Create a Supabase client configured to use cookies
  const supabase = createClient(req)

  const {
    data: { user },
  } = await supabase.auth.getUser()

  if (
    !user &&
    authRequiredRouteRegexes.some((pattern) =>
      pattern.test(req.nextUrl.pathname),
    )
  ) {
    const absoluteURL = new URL(ROUTES.AUTH_LOGIN.path, req.nextUrl.origin)
    // Add CSP headers to the response since we are going to login page
    // TODO: not sure if this is already done by the middleware being called again when redirecting?
    return addContentSecurityPolicyToRes(
      NextResponse.redirect(absoluteURL.toString()),
    )
  }

  // TODO: Add the session to the response headers?
  return res
}

async function redirectToAppFromLogin(req: NextRequest, res: NextResponse): Promise<NextResponse> {
  const supabase = createClient(req)

  const {
    data: { user},
  } = await supabase.auth.getUser()

  const session = (await supabase.auth.getSession()).data.session

  if (user) {    
    const userData = await getUser(user.id, session)    

    if (!userData.is_onboarded) {
      return NextResponse.redirect(new URL('/en/app/onboarding', req.url))
    }

    return NextResponse.redirect(new URL('/en/app', req.url))
  }

  return addContentSecurityPolicyToRes(res)
} 

function isAuthRequiredPagesRouterRoute(url: URL): boolean {
  return authRequiredRouteRegexes.some((regex) => regex.test(url.pathname))
}

function isAppRouterRoute(url: URL): boolean {
  return appRouterRoutes.some((route) => url.pathname.includes(route))
}

function isAuthRoute(url: URL): boolean {
  return url.pathname.includes('/signin')
}


function getLocale(request: NextRequest): string | undefined {
  // Negotiator expects plain object so we need to transform headers
  const negotiatorHeaders: Record<string, string> = {};
  request.headers.forEach((value, key) => (negotiatorHeaders[key] = value));

  // Use negotiator and intl-localematcher to get best locale
  const languages = new Negotiator({ headers: negotiatorHeaders }).languages(
    i18n.locales,
  );

  const locale = matchLocale(languages, i18n.locales, i18n.defaultLocale);

  return locale;
}

export function middleware(req: NextRequest) {
  const pathname = req.nextUrl.pathname;

  // // `/_next/` and `/api/` are ignored by the watcher, but we need to ignore files in `public` manually.
  // // If you have one
  // if (
  //   [
  //     '/manifest.json',
  //     '/favicon.ico',
  //     // Your other files in `public`
  //   ].includes(pathname)
  // )
  //   return

  // Check if there is any supported locale in the pathname
  const pathnameIsMissingLocale = i18n.locales.every(
    (locale) =>
      !pathname.startsWith(`/${locale}/`) && pathname !== `/${locale}`,
  );

  // Redirect if there is no locale
  if (pathnameIsMissingLocale) {
    const locale = getLocale(req);

    // e.g. incoming request is /products
    // The new URL is now /en-US/products
    return NextResponse.redirect(
      new URL(
        `/${locale}${pathname.startsWith("/") ? "" : "/"}${pathname}`,
        req.url,
      ),
    );
  }

  const res = NextResponse.next({
    request: {
      headers: new Headers(req.headers),
    },
  })

  // If it's login/signup route, add strict CSP headers, to avoid clickjacking attacks
  // TODO: we should add a CSP header to all the routes, not only the /auth ones
  if (isAuthRoute(req.nextUrl)) return redirectToAppFromLogin(req, res)

  // Next.js App Router
  // WARNING: do not use this for authenticated routes, since we are not redirecting to the login page if the user is not authenticated
  if (isAppRouterRoute(req.nextUrl)) return updateSession(req, res)

  // Next.js Pages Router //
  if (isAuthRequiredPagesRouterRoute(req.nextUrl)) {    
    return authenticateRes(req, res)
  }

  return res
}

export const config = {
  // Matcher ignoring `/_next/`, `/api/`, and backend API routes like `/ai-summary`, `/health`, `/github`
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico|ai-summary|health|github).*)"],
};
