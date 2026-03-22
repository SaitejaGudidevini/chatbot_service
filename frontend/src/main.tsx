import { StrictMode, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  createHashRouter,
  Navigate,
  RouterProvider,
} from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { App } from './App'
import { AuthGuard } from './components/layout/AuthGuard'
import { ToastContainer } from './components/ui/Toast'
import { LoginPage } from './pages/LoginPage'
import { ChatPage } from './pages/ChatPage'
import { AdminPage } from './pages/AdminPage'
import { EditorPage } from './pages/EditorPage'
import { BrowsePage } from './pages/BrowsePage'
import { SettingsPage } from './pages/SettingsPage'
import { useThemeStore } from './stores/theme-store'
import './index.css'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
})

const router = createHashRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    element: <AuthGuard />,
    children: [
      {
        element: <App />,
        children: [
          { index: true, element: <Navigate to="/chat" replace /> },
          { path: '/chat', element: <ChatPage /> },
          { path: '/admin', element: <AdminPage /> },
          { path: '/editor', element: <EditorPage /> },
          { path: '/browse', element: <BrowsePage /> },
          { path: '/settings', element: <SettingsPage /> },
        ],
      },
    ],
  },
])

function ThemeInit() {
  const theme = useThemeStore((s) => s.theme)
  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
  }, [theme])
  return null
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <ThemeInit />
      <RouterProvider router={router} />
      <ToastContainer />
    </QueryClientProvider>
  </StrictMode>,
)
