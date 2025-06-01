'use client'

import { createContext, useContext, useEffect, useState } from 'react'
import { createClient } from '@/utils/supabase/client'
import { Session, SupabaseClient, User } from '@supabase/supabase-js'

const SessionContext = createContext<{
  session: Session | null
  loading: boolean
  supabase: SupabaseClient | null
}>({
  session: null,
  loading: true,
  supabase: null,
})

export function SessionProvider({ initialSession, children }: { initialSession: Session | null, children: React.ReactNode }) {  
  const [session, setSession] = useState<Session | null>(initialSession)
  const [loading, setLoading] = useState(true)
  const supabase = createClient()

  useEffect(() => {
    let mounted = true

    async function getSession() {
      const {
        data: { session: supabaseSession },
        error,
      } = await supabase.auth.getSession()

      // only update the react state if the component is still mounted
      if (mounted) {
        if (error) {          
          setLoading(false)
          return
        }
        setSession(supabaseSession)
        setLoading(false)
      }
    }

    getSession()

    return () => {
      mounted = false
    }
  }, [initialSession, supabase.auth])

  return (
    <SessionContext.Provider value={{ session, loading, supabase }}>
      {children}
    </SessionContext.Provider>
  )
}

export const useSupabaseClient = () => {
  const context = useContext(SessionContext)
  if (context === undefined) {
    throw new Error('useSupabaseClient must be used within an SessionContextProvider.')
  }
  return context.supabase
}

export const useSession = () => {
  const context = useContext(SessionContext)

  if (context === undefined) {
    throw new Error('useSession must be used within an AuthContextProvider.')
  }

  return context.session
}

export const useUser = (): User | null => {
  const context = useContext(SessionContext)
  if (context === undefined) {
    throw new Error(`useUser must be used within a SessionContextProvider.`)
  }

  return context.session?.user ?? null
}
