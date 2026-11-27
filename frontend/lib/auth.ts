import NextAuth, { NextAuthOptions } from 'next-auth'
import CredentialsProvider from 'next-auth/providers/credentials'

const INTERNAL_API_URL = (
  process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

interface BackendLoginResponse {
  token: string
  user: {
    id: number
    email: string
    first_name?: string
    last_name?: string
    role: string
  }
}

export const authOptions: NextAuthOptions = {
  providers: [
    CredentialsProvider({
      name: 'credentials',
      credentials: {
        email: { label: 'Email', type: 'email' },
        password: { label: 'Password', type: 'password' },
      },
      async authorize(credentials) {
        if (!credentials?.email || !credentials?.password) {
          return null
        }

        try {
          const res = await fetch(`${INTERNAL_API_URL}/api/auth/login/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              email: credentials.email,
              password: credentials.password,
            }),
            cache: 'no-store',
          })

          if (!res.ok) {
            return null
          }

          const data = (await res.json()) as BackendLoginResponse
          if (!data?.token || !data?.user?.role) {
            return null
          }

          const fullName = `${data.user.first_name ?? ''} ${data.user.last_name ?? ''}`.trim()

          return {
            id: String(data.user.id),
            email: data.user.email,
            name: fullName || data.user.email,
            role: data.user.role,
            apiToken: data.token,
          }
        } catch (error) {
          console.error('Auth provider error:', error)
          return null
        }
      },
    }),
  ],
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.role = (user as any).role
        token.apiToken = (user as any).apiToken
      }
      return token
    },
    async session({ session, token }) {
      if (session.user) {
        session.user.id = String(token.sub ?? '')
        session.user.role = (token.role as string) ?? ''
        // The API token is deliberately NOT copied into the session payload.
        // It stays inside the encrypted, HttpOnly JWT cookie and is only read
        // server-side by the authenticated reverse proxy.
      }
      return session
    },
  },
  pages: {
    signIn: '/login',
    error: '/login',
  },
  session: {
    strategy: 'jwt',
    maxAge: 8 * 60 * 60,
  },
  secret: process.env.NEXTAUTH_SECRET,
}
