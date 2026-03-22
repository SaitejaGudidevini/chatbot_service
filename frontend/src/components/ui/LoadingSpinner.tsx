export function LoadingSpinner({ size = 'md' }: { size?: 'sm' | 'md' | 'lg' }) {
  const sizeClasses = {
    sm: 'w-4 h-4 border-2',
    md: 'w-6 h-6 border-[3px]',
    lg: 'w-10 h-10 border-4',
  }
  return (
    <div
      className={`${sizeClasses[size]} border-gray-600 dark:border-gray-400 border-t-indigo-400 rounded-full animate-spin`}
    />
  )
}
