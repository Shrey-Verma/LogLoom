import { LoginForm } from "@/components/ui/auth/login-form"

export default function LoginPage() {
  return (
    <div className="flex min-h-svh w-full flex-col items-center justify-between bg-background p-6 md:p-10">
      <div className="flex" />
      <div className="w-full max-w-sm">
        <LoginForm />
      </div>
      <div className="text-balance text-center text-xs text-muted-foreground [&_a]:underline [&_a]:underline-offset-4 hover:[&_a]:text-primary">
        By clicking continue, you agree to our <a href="#">Terms of Service</a>{" "}
        and <a href="#">Privacy Policy</a>.
      </div>
    </div>
  )
}
