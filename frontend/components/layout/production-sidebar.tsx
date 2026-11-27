"use client"

import { ReactNode } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { signOut } from 'next-auth/react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import {
  LayoutDashboard,
  Users,
  Package,
  Truck,
  CreditCard,
  BarChart3,
  Settings,
  LogOut,
  ShoppingCart,
  Factory,
  ClipboardList,
  FileText,
  Warehouse,
  AlertTriangle,
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', href: '/dashboard/production', icon: LayoutDashboard },
  { name: 'Production Runs', href: '/dashboard/production/runs', icon: Factory },
  { name: 'BOM Management', href: '/dashboard/production/boms', icon: Package },
  { name: 'Material Issues', href: '/dashboard/production/issues', icon: ClipboardList },
  { name: 'Output Recording', href: '/dashboard/production/output', icon: ClipboardList },
  { name: 'Variance Analysis', href: '/dashboard/production/variance', icon: AlertTriangle },
  { name: 'Wastage', href: '/dashboard/production/waste', icon: AlertTriangle },
  { name: 'Costing', href: '/dashboard/production/costing', icon: CreditCard },
  { name: 'Reports', href: '/dashboard/production/reports', icon: BarChart3 },
]

export function ProductionSidebar() {
  const pathname = usePathname()

  return (
    <nav className="flex flex-col h-full p-4 space-y-1">
      <div className="px-2 py-3">
        <h2 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
          Production
        </h2>
      </div>
      <ul className="flex-1 space-y-1" role="list">
        {navigation.map((item) => {
          const isActive = pathname === item.href || pathname.startsWith(item.href + '/')
          return (
            <li key={item.name}>
              <Link
                href={item.href}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
                )}
              >
                <item.icon className="h-5 w-5" aria-hidden="true" />
                {item.name}
              </Link>
            </li>
          )
        })}
      </ul>
      <div className="border-t pt-4">
        <Button
          variant="ghost"
          className="w-full justify-start text-destructive hover:text-destructive"
          onClick={() => signOut({ callbackUrl: '/login' })}
        >
          <LogOut className="mr-2 h-5 w-5" aria-hidden="true" />
          Sign out
        </Button>
      </div>
    </nav>
  )
}