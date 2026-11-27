"use client"

import { ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface DashboardLayoutProps {
  children: ReactNode
  sidebar: ReactNode
}

export function DashboardLayout({ children, sidebar }: DashboardLayoutProps) {
  return (
    <div className="flex h-screen bg-background">
      <aside className={cn(
        "w-64 flex-shrink-0 border-r bg-card",
        "hidden lg:block"
      )}>
        {sidebar}
      </aside>
      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="h-16 border-b bg-card px-4 flex items-center justify-between">
          <h1 className="text-xl font-semibold">Order-to-Audit ERP</h1>
          <div className="flex items-center gap-4">
            <span className="text-sm text-muted-foreground">NIT Snacks Pvt Ltd</span>
          </div>
        </header>
        <main className="flex-1 overflow-auto p-6">
          {children}
        </main>
      </div>
    </div>
  )
}

export function MobileSidebar({ children }: { children: ReactNode }) {
  return (
    <aside className="fixed inset-y-0 left-0 z-50 w-64 bg-card border-r transform transition-transform lg:hidden">
      {children}
    </aside>
  )
}