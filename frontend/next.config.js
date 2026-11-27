/** @type {import('next').NextConfig} */
const backendUrl = (process.env.INTERNAL_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Django REST endpoints are addressed with a trailing slash.  Without this,
  // Next.js would answer /api/backend/sales/orders/ with a 308 redirect to the
  // slash-less form, which breaks the reverse proxy round-trip.
  skipTrailingSlashRedirect: true,
  images: {
    domains: ['localhost'],
  },
  async rewrites() {
    return [
      // Django auth endpoints (login/logout/me/change-password).
      // These are called server-side by NextAuth; the browser never sees them.
      {
        source: '/api/auth/login',
        destination: `${backendUrl}/api/auth/login/`,
      },
      {
        source: '/api/auth/logout',
        destination: `${backendUrl}/api/auth/logout/`,
      },
      {
        source: '/api/auth/me',
        destination: `${backendUrl}/api/auth/me/`,
      },
      {
        source: '/api/auth/change-password',
        destination: `${backendUrl}/api/auth/change-password/`,
      },
      // Django user / assignment management
      {
        source: '/api/auth/users/:path*',
        destination: `${backendUrl}/api/auth/users/:path*`,
      },
      {
        source: '/api/auth/assignments/:path*',
        destination: `${backendUrl}/api/auth/assignments/:path*`,
      },
      // Browser API traffic is served by the authenticated reverse proxy at
      // /api/backend/* which injects the Django token server-side.
    ]
  },
  async headers() {
    return [
      {
        source: '/:path*',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'X-Frame-Options', value: 'DENY' },
          { key: 'Referrer-Policy', value: 'same-origin' },
          { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
          { key: 'Cross-Origin-Opener-Policy', value: 'same-origin' },
          { key: 'Cross-Origin-Resource-Policy', value: 'same-origin' },
          { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains; preload' },
        ],
      },
    ]
  },
}

module.exports = nextConfig
