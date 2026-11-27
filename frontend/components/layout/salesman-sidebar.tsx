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
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', href: '/dashboard/salesman', icon: LayoutDashboard },
  { name: 'Create Order', href: '/dashboard/salesman/create-order', icon: ShoppingCart },
  { name: 'My Customers', href: '/dashboard/salesman/customers', icon: Users },
  { name: 'Product Catalogue', href: '/dashboard/salesman/products', icon: Package },
  { name: 'My Orders', href: '/dashboard/salesman/orders', icon: ClipboardList },
  { name: 'Sales History', href: '/dashboard/salesman/history', icon: BarChart3 },
]

export function SalesmanSidebar() {
  const pathname = usePathname()

  return (
    <nav className="flex flex-col h-full p-4 space-y-1">
      <div className="px-2 py-3">
        <h2 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
          Sales Portal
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