import { NextRequest, NextResponse } from 'next/server'
import { getToken } from 'next-auth/jwt'

/**
 * Edge middleware: block unauthenticated access to dashboard routes before the
 * page renders.  This is a UX guard only — the Django API remains the
 * authorization authority and enforces the real role matrix.
 */
export async function middleware(request: NextRequest) {
  const { pathname, search } = request.nextUrl

  const token = await getToken({ req: request })
  const isAuthenticated = Boolean(token)

  if (!isAuthenticated) {
    const loginUrl = new URL('/login', request.url)
    loginUrl.searchParams.set('callbackUrl', `${pathname}${search}`)
    return NextResponse.redirect(loginUrl)
  }

  return NextResponse.next()
}

export const config = {
  matcher: ['/dashboard/:path*', '/reports/:path*'],
}
