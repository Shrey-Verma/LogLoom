import { createServerClient } from '@supabase/ssr';
import { cookies } from 'next/headers';
import { Database } from '@/utils/supabase/types_db';

// Define a function to create a Supabase client for server-side operations
// The function takes a cookie store created with next/headers cookies as an argument
export const createClient = async () => {
  const cookieStore = await cookies();

  return createServerClient<Database>(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll: async () => {
          const cookies = cookieStore.getAll();
          return cookies.map(cookie => ({
            name: cookie.name,
            value: cookie.value
          }));
        },
        setAll: async (newCookies) => {
          try {
            newCookies.forEach(cookie => {
              cookieStore.set({
                name: cookie.name,
                value: cookie.value,
                ...cookie.options
              });
            });
          } catch {
            // If setAll is called from a Server Component, an error may occur
            // This can be ignored if there is middleware refreshing user sessions
            console.log('ERROR: setting cookies')
          }
        }
      }
    }
  );
};
