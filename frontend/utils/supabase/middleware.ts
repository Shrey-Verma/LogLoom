import { createServerClient, type CookieOptions } from '@supabase/ssr'
import { NextResponse, type NextRequest } from 'next/server'
import { Database } from '@/utils/supabase/types_db'

export const createClient = (request: NextRequest) => {
  const cookieStore = {
    getAll: async () => {
      const cookies = request.cookies.getAll()
      return cookies.map(cookie => ({
        name: cookie.name,
        value: cookie.value     
      }))
    },
    setAll: async (newCookies: { name: string, value: string, options?: CookieOptions }[]) => {
      newCookies.forEach(cookie => {
        request.cookies.set({
          name: cookie.name,
          value: cookie.value,
          ...cookie.options
        })
      })
    }
  }

  return createServerClient<Database>(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: cookieStore
    }
  )
}
export async function updateSession(req: NextRequest, res: NextResponse): Promise<NextResponse> {
  const supabase = createClient(req)

  await supabase.auth.getUser()

  return res
}
