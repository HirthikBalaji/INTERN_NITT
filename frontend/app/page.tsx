import { redirect } from 'next/navigation'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth'

export default async function Home() {
  const session = await getServerSession(authOptions)
  
  if (!session || !session.user) {
    redirect('/login')
  }
  
  // Redirect based on role
  const roleRedirects: Record<string, string> = {
    'OWNER': '/dashboard/owner',
    'FACTORY_ADMIN': '/dashboard/admin',
    'PRODUCTION_SUPERVISOR': '/dashboard/production',
    'ACCOUNTANT': '/dashboard/accountant',
    'SALESMAN': '/dashboard/salesman',
  }
  
  const role = session.user?.role
  redirect((role && roleRedirects[role]) || '/dashboard')
}
