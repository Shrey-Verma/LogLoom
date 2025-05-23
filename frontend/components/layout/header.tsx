import Link from 'next/link'
import { Button } from '@/components/ui-old/button'
import { Container } from '@/components/ui-old/container'
import { GebindBrand } from '@/components/ui/logo/gebind-brand'
import { ROUTES } from '@/lib/routes'

export function Header() {
  return (
    <header className="py-4 md:py-6">
      <Container>
        <div className="flex items-center justify-between">
          <div className="flex-shrink-0">
            <Link
              href="/"
              className="flex items-center gap-4 outline-none focus-visible:ring-1 focus-visible:ring-gray-900 focus-visible:ring-offset-2"
            >
              <GebindBrand />
            </Link>
          </div>

          <div className="flex lg:hidden">
            <Button variant="ghost" size="icon">
              <svg
                className="h-7 w-7"
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="1.5"
                  d="M4 6h16M4 12h16M4 18h16"
                />
              </svg>
            </Button>
          </div>

          {/*<div className="hidden lg:flex lg:flex-1 lg:items-center lg:justify-center lg:space-x-4 xl:space-x-8">
            <Button variant="ghost" asChild>
              <Link href="#">About</Link>
            </Button>
            <Button variant="ghost" asChild>
              <Link href="#">Customers</Link>
            </Button>
            <Button variant="ghost" asChild>
              <Link href="#">Contact</Link>
            </Button>
          </div>*/
          }

          <div className="hidden lg:flex lg:items-center lg:space-x-8 xl:space-x-10">
            <Button variant="ghost" asChild>
              <Link href={ROUTES.AUTH_LOGIN.path}>Sign in</Link>
            </Button>
          </div>
        </div>
      </Container>
    </header>
  )
}
