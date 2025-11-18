'use client';

import { Session, SupabaseClient } from '@supabase/supabase-js';

/**
 * Checks if a JWT token is expired or will expire soon
 * @param token - The JWT token to check
 * @param bufferSeconds - Number of seconds before expiration to consider as "expiring soon" (default: 60)
 * @returns true if token is expired or expiring soon, false otherwise
 */
function isTokenExpiringSoon(token: string, bufferSeconds: number = 60): boolean {
  try {
    // JWT tokens have three parts separated by dots: header.payload.signature
    const parts = token.split('.');
    if (parts.length !== 3) {
      return true; // Invalid token format, consider it expired
    }

    // Decode the payload (second part)
    const payload = JSON.parse(atob(parts[1]));
    const exp = payload.exp; // Expiration timestamp in seconds

    if (!exp) {
      return true; // No expiration claim, consider it expired
    }

    // Check if token is expired or will expire within bufferSeconds
    const now = Math.floor(Date.now() / 1000);
    return exp <= (now + bufferSeconds);
  } catch (error) {
    console.error('Error checking token expiration:', error);
    return true; // On error, consider it expired to be safe
  }
}

/**
 * Ensures the session has a fresh, valid access token.
 * Refreshes the session if the token is expired or expiring soon.
 * 
 * @param supabase - The Supabase client instance
 * @param currentSession - The current session (can be null)
 * @param bufferSeconds - Number of seconds before expiration to trigger refresh (default: 60)
 * @returns The refreshed or current session, or null if refresh fails
 */
export async function ensureFreshSession(
  supabase: SupabaseClient,
  currentSession: Session | null,
  bufferSeconds: number = 60
): Promise<Session | null> {
  // If no session exists, try to get one
  if (!currentSession) {
    const { data: { session }, error } = await supabase.auth.getSession();
    if (error || !session) {
      console.error('No session available:', error);
      return null;
    }
    currentSession = session;
  }

  // Check if the access token is expiring soon
  if (!currentSession.access_token) {
    console.warn('Session has no access token');
    return null;
  }

  if (isTokenExpiringSoon(currentSession.access_token, bufferSeconds)) {
    console.log('Token is expired or expiring soon, refreshing session...');
    
    try {
      const { data: { session: refreshedSession }, error: refreshError } = 
        await supabase.auth.refreshSession(currentSession);

      if (refreshError) {
        console.error('Error refreshing session:', refreshError);
        return null;
      }

      if (!refreshedSession) {
        console.warn('Refresh returned no session');
        return null;
      }

      console.log('Session refreshed successfully');
      return refreshedSession;
    } catch (error) {
      console.error('Exception while refreshing session:', error);
      return null;
    }
  }

  // Token is still valid, return current session
  return currentSession;
}

