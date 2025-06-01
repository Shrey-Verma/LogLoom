'use client'

import { useEffect } from 'react'
import { useSupabaseClient } from '@/providers/session-provider'
import { useRouter } from 'next/navigation'

export default function SignOutPage() {
  const router = useRouter()
  const supabase = useSupabaseClient()

  useEffect(() => {
    const signOut = async () => {
      if (supabase) {
        await supabase.auth.signOut()        
      }
    }
    
    signOut()
  }, [router, supabase])

  return (
    <div className="flex min-h-svh w-full flex-col items-center justify-center bg-background p-6 md:p-10">
      <div className="w-full max-w-sm text-center">
        <h1 className="text-4xl font-bold mb-4">Good bye ✌️</h1>
        <p className="text-muted-foreground">
          Thank you for using our platform. <a href="#" className="underline underline-offset-4 hover:text-primary">Contact Support</a> if you need assistance.
        </p>
      </div>
    </div>
  )
}
