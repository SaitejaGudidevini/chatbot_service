import { NavLink } from 'react-router-dom'
import { ThemeToggle } from './ThemeToggle'
import { useAuthStore } from '../../stores/auth-store'

const tabs = [
  { to: '/chat', label: 'Chat' },
  { to: '/admin', label: 'Admin' },
  { to: '/editor', label: 'Editor' },
  { to: '/browse', label: 'Browse' },
  { to: '/settings', label: 'Settings' },
]

export function TabBar() {
  const logout = useAuthStore((s) => s.logout)

  return (
    <nav className="flex items-center bg-[#1a1a2e] dark:bg-[#0d0d1a] sticky top-0 z-50">
      {tabs.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          className={({ isActive }) =>
            `px-7 py-3.5 text-sm cursor-pointer border-b-[3px] transition-all ${
              isActive
                ? 'text-white border-accent'
                : 'text-gray-500 border-transparent hover:text-white'
            }`
          }
        >
          {tab.label}
        </NavLink>
      ))}
      <div className="flex-1" />
      <ThemeToggle />
      <button
        onClick={logout}
        className="px-4 py-2 text-gray-500 text-[13px] hover:text-red-400 transition-colors mr-3"
      >
        Logout
      </button>
    </nav>
  )
}
