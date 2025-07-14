import { NextResponse } from 'next/server'

function nonceHeader(): string {
  return Buffer.from(crypto.randomUUID()).toString('base64')
}

function cspHeader(nonce: string): string {
  // Explanation of policies:
  // - default-src 'self'; // Default policy
  // - script-src 'self' 'nonce-${nonce}' 'strict-dynamic'; // Avoids loading scripts from other domains
  // - style-src 'self' 'nonce-${nonce}'; // Avoids loading styles from other domains
  // - img-src 'self' blob: data:; // Allows loading images from the same domain
  // - font-src 'self'; // Avoids loading fonts from other domains
  // - object-src 'none'; // Avoids plugins like Flash
  // - base-uri 'self'; // Avoids <base> tag to be set to other domains
  // - form-action 'self'; // Avoids form submissions to other domains
  // - frame-ancestors 'none'; // Avoids the page to be rendered in an iframe
  // - upgrade-insecure-requests; // Redirects HTTP to HTTPS
  const strictCSPHeader = `
      default-src 'self';
      script-src 'self' 'nonce-${nonce}' 'strict-dynamic' 'unsafe-inline';
      style-src 'self' 'nonce-${nonce}' 'unsafe-inline';
      img-src 'self' blob: data: https:;
      font-src 'self' data:;
      object-src 'none';
      base-uri 'self';
      form-action 'self';
      frame-ancestors 'none';
      connect-src 'self' https:;
      upgrade-insecure-requests;
  `
  // Just avoids the page to be rendered in an iframe
  const lightCSPHeader = `
      frame-ancestors 'none';
  `
  // Replace newline characters and spaces
  // Use lightCSPHeader for now, can switch to strictCSPHeader if needed
  const contentSecurityPolicyHeaderValue = lightCSPHeader
    .replace(/\s{2,}/g, ' ')
    .trim()
  return contentSecurityPolicyHeaderValue
}

// Protects the response from clickjacking attacks by avoiding the page to be rendered in an iframe
export function addContentSecurityPolicyToRes(res: NextResponse): NextResponse {
  const nonce = nonceHeader()
  const contentSecurityPolicyHeaderValue = cspHeader(nonce)

  res.headers.set('x-nonce', nonce)
  res.headers.set('X-Frame-Options', 'DENY') // Avoids the page to be rendered in an iframe
  res.headers.set('Content-Security-Policy', contentSecurityPolicyHeaderValue)

  return res
} 