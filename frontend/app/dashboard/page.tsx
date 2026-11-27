import { redirect } from 'next/navigation'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'
import { ROLE_HOME } from '@/lib/auth-guard'

/** Entry point for `/dashboard` — sends each role to its own home screen. */
export default async function DashboardIndexPage() {
  const session = await getServerSession(authOptions)

  if (!session?.user) {
    redirect('/login')
  }

  redirect(ROLE_HOME[session.user.role] || '/login')
}
