import { Sun, Moon, LogOut } from 'lucide-react'
import { useThemeStore } from '../../stores/theme-store'
import { useAuthStore } from '../../stores/auth-store'

export function TopBar() {
  const { theme, toggle } = useThemeStore()
  const logout = useAuthStore((s) => s.logout)

  return (
    <header className="sticky top-0 z-50 bg-surface/80 backdrop-blur-xl border-b border-border/50">
      <div className="flex items-center gap-4 px-6 py-3">
        {/* Logo */}
        <div className="flex items-center gap-3 mr-4">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#6366F1] to-[#22D3EE] flex items-center justify-center">
            <span className="text-white font-bold text-sm">S</span>
          </div>
          <span className="font-semibold text-foreground">Starship</span>
        </div>

        <div className="flex-1" />

        <div className="flex items-center gap-1">
          {/* Theme Toggle */}
          <button
            onClick={toggle}
            className="p-2 rounded-lg hover:bg-elevated transition-colors text-foreground-secondary"
            title="Toggle theme"
          >
            {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
          </button>

          {/* Logout */}
          <button
            onClick={logout}
            className="p-2 rounded-lg hover:bg-elevated transition-colors text-foreground-secondary hover:text-danger"
            title="Logout"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </div>
    </header>
  )
}
