import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'motion/react'
import { LogIn } from 'lucide-react'
import { useLogin } from '../hooks/use-login'
import { useAuthStore } from '../stores/auth-store'
import { useThemeStore } from '../stores/theme-store'
import { toast } from '../components/ui/Toast'

export function LoginPage() {
  const [password, setPassword] = useState('')
  const navigate = useNavigate()
  const isLoggedIn = useAuthStore((s) => s.isLoggedIn())
  const theme = useThemeStore((s) => s.theme)
  const loginMutation = useLogin()

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
  }, [theme])

  useEffect(() => {
    if (isLoggedIn) navigate('/chat', { replace: true })
  }, [isLoggedIn, navigate])

  const handleSubmit = () => {
    if (!password) return
    loginMutation.mutate(password, {
      onSuccess: (data) => {
        toast(`Welcome, ${data.client_name}!`)
        navigate('/chat', { replace: true })
      },
      onError: (err) => {
        toast(err.message, 'error')
      },
    })
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="bg-surface rounded-xl border border-border/50 p-10 w-full max-w-[400px] shadow-2xl"
      >
        {/* Logo */}
        <div className="flex items-center justify-center gap-3 mb-8">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-[#6366F1] to-[#22D3EE] flex items-center justify-center">
            <span className="text-white font-bold text-lg">S</span>
          </div>
          <span className="text-xl font-semibold text-foreground">Starship</span>
        </div>

        <h2 className="text-lg font-semibold text-foreground text-center mb-1">Welcome back</h2>
        <p className="text-sm text-foreground-muted text-center mb-6">Enter your password to continue</p>

        {loginMutation.error && (
          <div className="px-4 py-2.5 bg-[#EF4444]/10 border border-[#EF4444]/30 text-[#EF4444] rounded-lg mb-4 text-sm">
            {loginMutation.error.message}
          </div>
        )}

        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
          placeholder="Password"
          className="w-full px-4 py-3 bg-elevated rounded-lg border border-border text-sm text-foreground placeholder:text-foreground-muted focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] transition-all mb-4"
        />

        <button
          onClick={handleSubmit}
          disabled={loginMutation.isPending}
          className="w-full py-3 bg-[#6366F1] text-white rounded-lg text-sm font-medium flex items-center justify-center gap-2 hover:bg-[#6366F1]/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg shadow-[#6366F1]/20"
        >
          {loginMutation.isPending ? (
            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
            <LogIn className="w-4 h-4" />
          )}
          {loginMutation.isPending ? 'Signing in...' : 'Sign In'}
        </button>
      </motion.div>
    </div>
  )
}
