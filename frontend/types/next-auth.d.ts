import type { DefaultSession } from 'next-auth'

declare module 'next-auth' {
  interface Session {
    user: {
      id: string
      role: string
      email: string
      name: string
      /** Django API token — server-side only, never serialised to the browser. */
      apiToken?: string
    } & DefaultSession['user']
  }

  interface User {
    role?: string
    apiToken?: string
  }
}

declare module 'next-auth/jwt' {
  interface JWT {
    role?: string
    apiToken?: string
  }
}
