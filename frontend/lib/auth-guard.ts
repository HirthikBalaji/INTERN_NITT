import { getServerSession } from 'next-auth'
import { redirect } from 'next/navigation'
import { authOptions } from '@/lib/auth'

export const ROLE_HOME: Record<string, string> = {
  OWNER: '/dashboard/owner',
  FACTORY_ADMIN: '/dashboard/admin',
  PRODUCTION_SUPERVISOR: '/dashboard/production',
  ACCOUNTANT: '/dashboard/accountant',
  SALESMAN: '/dashboard/salesman',
}

/** Server-side route guard. The backend remains the authorization authority. */
export async function requireRole(allowedRoles: string[]) {
  const session = await getServerSession(authOptions)
  const role = session?.user?.role as string | undefined

  if (!session?.user) {
    redirect('/login')
  }
  if (!role || !allowedRoles.includes(role)) {
    redirect(role ? ROLE_HOME[role] || '/login' : '/login')
  }
  return { session, role }
}
