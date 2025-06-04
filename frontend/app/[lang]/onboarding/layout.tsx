import type { ReactNode } from "react"

export default function OnboardingLayout({ children }: { children: ReactNode }) {  
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-3xl bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="p-8">          
          {children}
        </div>
      </div>
    </div>
  )
}
