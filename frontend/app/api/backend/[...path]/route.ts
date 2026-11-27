import { NextRequest, NextResponse } from 'next/server'
import { getToken } from 'next-auth/jwt'

/**
 * Authenticated reverse proxy to the Django API.
 *
 * The browser never sees the Django API token: it lives inside the HttpOnly
 * NextAuth session cookie.  This route handler reads that cookie on the
 * server, attaches the Django token as an ``Authorization: Token <key>``
 * header and forwards the request to the backend.
 *
 * Benefits:
 *  - no token in localStorage / JS / browser devtools
 *  - same-origin only, so no CORS/CSRF exposure of the API
 *  - the backend stays the single authorization authority
 */
export const dynamic = 'force-dynamic'

const BACKEND_URL = (process.env.INTERNAL_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

const METHODS_WITHOUT_BODY = ['GET', 'HEAD']

type RouteContext = { params: { path: string[] } }

async function proxy(request: NextRequest, context: RouteContext): Promise<NextResponse> {
  const sessionToken = await getToken({ req: request })

  if (!sessionToken?.apiToken) {
    return NextResponse.json(
      { detail: 'Authentication required. Please sign in again.' },
      { status: 401 }
    )
  }

  const segments = (context.params?.path ?? []).filter(Boolean)
  if (segments.length === 0) {
    return NextResponse.json({ detail: 'Not found.' }, { status: 404 })
  }

  // Every Django REST endpoint in this project is mounted with a trailing
  // slash.  Django's CommonMiddleware answers a slash-less request with a
  // 301, so the proxy always appends the slash and performs a single,
  // non-redirecting round-trip.
  const target = new URL(`${BACKEND_URL}/api/${segments.map(encodeURIComponent).join('/')}/`)
  request.nextUrl.searchParams.forEach((value, key) => {
    target.searchParams.append(key, value)
  })

  const headers = new Headers()
  const contentType = request.headers.get('content-type')
  if (contentType) {
    headers.set('content-type', contentType)
  }
  headers.set('authorization', `Token ${sessionToken.apiToken}`)
  headers.set('accept', request.headers.get('accept') || 'application/json')

  const hasBody = !METHODS_WITHOUT_BODY.includes(request.method)

  let upstream: Response
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body: hasBody ? await request.arrayBuffer() : undefined,
      cache: 'no-store',
      redirect: 'manual',
    })
  } catch {
    return NextResponse.json(
      { detail: 'Backend service is unavailable. Please try again shortly.' },
      { status: 502 }
    )
  }

  const responseHeaders = new Headers()
  const upstreamType = upstream.headers.get('content-type')
  if (upstreamType) {
    responseHeaders.set('content-type', upstreamType)
  }
  const disposition = upstream.headers.get('content-disposition')
  if (disposition) {
    responseHeaders.set('content-disposition', disposition)
  }
  responseHeaders.set('cache-control', 'no-store')

  return new NextResponse(await upstream.arrayBuffer(), {
    status: upstream.status,
    headers: responseHeaders,
  })
}

export const GET = proxy
export const POST = proxy
export const PUT = proxy
export const PATCH = proxy
export const DELETE = proxy
export const HEAD = proxy
