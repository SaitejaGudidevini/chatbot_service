import { NavLink } from 'react-router-dom'
import { MessageSquare, PenLine, FolderTree, Users, Settings } from 'lucide-react'

const navItems = [
  { to: '/chat', icon: MessageSquare, label: 'Chat' },
  { to: '/editor', icon: PenLine, label: 'Editor' },
  { to: '/browse', icon: FolderTree, label: 'Browse' },
  { to: '/admin', icon: Users, label: 'Admin' },
  { to: '/settings', icon: Settings, label: 'Settings' },
]

export function NavRail() {
  return (
    <nav className="w-20 bg-surface border-r border-border/50 flex flex-col items-center py-6 gap-4 flex-shrink-0">
      {navItems.map(({ to, icon: Icon, label }) => (
        <NavLink
          key={to}
          to={to}
          className={({ isActive }) =>
            `flex flex-col items-center gap-1 p-3 rounded-lg relative group transition-all ${
              isActive
                ? 'text-[#6366F1]'
                : 'text-foreground-secondary hover:text-foreground hover:bg-elevated'
            }`
          }
        >
          {({ isActive }) => (
            <>
              {isActive && (
                <>
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-8 bg-[#6366F1] rounded-r" />
                  <div className="absolute inset-0 bg-[#6366F1]/10 rounded-lg blur-sm -z-10" />
                </>
              )}
              <Icon className="w-6 h-6" />
              <span className="text-xs">{label}</span>
            </>
          )}
        </NavLink>
      ))}
    </nav>
  )
}
