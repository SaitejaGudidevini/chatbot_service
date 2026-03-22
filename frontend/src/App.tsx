import { useEffect } from 'react'
import { Outlet } from 'react-router-dom'
import { NavRail } from './components/layout/NavRail'
import { TopBar } from './components/layout/TopBar'
import { useThemeStore } from './stores/theme-store'

export function App() {
  const theme = useThemeStore((s) => s.theme)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
  }, [theme])

  return (
    <div className="h-screen flex flex-col bg-background text-foreground transition-colors">
      <TopBar />
      <div className="flex flex-1 overflow-hidden">
        <NavRail />
        <main className="flex-1 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
