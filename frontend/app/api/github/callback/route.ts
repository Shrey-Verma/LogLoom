import { createClient } from '@/utils/supabase/server';
import { NextResponse } from 'next/server';
import { NextRequest } from 'next/server';
import { getErrorRedirect, getStatusRedirect } from '@/utils/helpers';
import { createConnection } from '@/domains/connection/connection-service';

export async function GET(request: NextRequest) {
  const requestUrl = new URL(request.url);
  const installationId = requestUrl.searchParams.get('installation_id');
  const setupAction = requestUrl.searchParams.get('setup_action');

  if (installationId) {
    //TODO: handle update action (database saves update as a new connection)
    try {
      const supabase = await createClient();
      const { data: { session } } = await supabase.auth.getSession();
      
      if (!session?.user) {
        return NextResponse.redirect(
          getErrorRedirect(
            `${requestUrl.origin}/signin`,
            'Authentication required',
            'Please sign in to connect your GitHub account.'
          )
        );
      }
      
      if (setupAction === 'install') {
      await createConnection({
        user_id: session.user.id,
        name: 'GitHub Integration',
        connection_provider: 'github',
        provider_data: {
          installation_id: installationId,          
          connected_at: new Date().toISOString()
        },
        created_at: null,
        updated_at: null
      }, session);
      
      return NextResponse.redirect(
        getStatusRedirect(
          `${requestUrl.origin}/en/app?installation_id=${installationId}`,
          'Success!',
          'GitHub App has been successfully connected.'
        )
      );
    } else if (setupAction === 'update') {
      
    } catch (error) {
      console.log('Error creating GitHub connection:', error);
      return NextResponse.redirect(
        getErrorRedirect(
          `${requestUrl.origin}/en/onboarding`,
          'Connection failed',
          'Failed to save GitHub connection. Please try again.'
        )
      );
    }
  }

  return NextResponse.redirect(`${requestUrl.origin}/en/app/github`);
}
