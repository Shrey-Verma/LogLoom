import { createClient } from '@/utils/supabase/server';
import { NextResponse } from 'next/server';
import { NextRequest } from 'next/server';
import { getErrorRedirect, getStatusRedirect } from '@/utils/helpers';
import { createUser } from '@/domains/user/user-service';

export async function GET(request: NextRequest) {
  // The `/auth/callback` route is required for the server-side auth flow implemented
  // by the `@supabase/ssr` package. It exchanges an auth code for the user's session.
  try {
    const requestUrl = new URL(request.url);
    const code = requestUrl.searchParams.get('code');  
    let has_onboarded = true

    if (code) {
      const supabase = await createClient();
      const {  error } = await supabase.auth.exchangeCodeForSession(code);        
      const { data: session } = await supabase.auth.getSession()
      
      await createUser(session?.session)    
      has_onboarded = false
      
      if (error) {
        return NextResponse.redirect(
          getErrorRedirect(
            `${requestUrl.origin}/signin`,
            error.name,
            "Sorry, we weren't able to log you in. Please try again."
          )
        );
      }
    }

    // URL to redirect to after sign in process completes
    return NextResponse.redirect(
      getStatusRedirect(
        has_onboarded ? `${requestUrl.origin}/app/repositories` : `${requestUrl.origin}/app/onboarding`,
        'Success!',
        'You are now signed in.'
      )
    );
  } catch (error) {
    console.error(error)
    return NextResponse.redirect(
      getErrorRedirect(
        `${request.url}/signin`,
        'UnexpectedError',
        "An unexpected error occurred. Please try again."
      )
    );
  }
}
