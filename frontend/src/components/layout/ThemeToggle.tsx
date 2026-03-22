import { useThemeStore } from '../../stores/theme-store'

export function ThemeToggle() {
  const { theme, toggle } = useThemeStore()

  return (
    <button
      onClick={toggle}
      className="p-1.5 px-3 text-base text-gray-500 hover:text-white hover:bg-white/10 rounded-md transition-colors"
      title="Toggle dark/light mode"
    >
      {theme === 'dark' ? '\u2600\uFE0F' : '\uD83C\uDF19'}
    </button>
  )
}
