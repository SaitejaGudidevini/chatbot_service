const variants = {
  high: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
  medium: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400',
  low: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400',
  ok: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
  warn: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400',
  published: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
  draft: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400',
  archived: 'bg-gray-200 text-gray-600 dark:bg-gray-700/50 dark:text-gray-400',
  approved: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
  pending: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400',
}

type BadgeVariant = keyof typeof variants

export function Badge({
  variant,
  children,
  className = '',
}: {
  variant: BadgeVariant
  children: React.ReactNode
  className?: string
}) {
  return (
    <span
      className={`inline-block px-2 py-0.5 rounded-xl text-xs font-semibold ${variants[variant]} ${className}`}
    >
      {children}
    </span>
  )
}

export function ConfidenceBadge({ score }: { score: number }) {
  const pct = (score * 100).toFixed(1)
  const tier = score >= 0.85 ? 'high' : score >= 0.5 ? 'medium' : 'low'
  return <Badge variant={tier}>{pct}%</Badge>
}
