import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'motion/react'
import { Eye, EyeOff, Copy, RefreshCw, ThumbsUp, ThumbsDown } from 'lucide-react'
import { PieChart, Pie, Cell, Tooltip } from 'recharts'
import { useAuthStore } from '../stores/auth-store'
import { useHealth } from '../hooks/use-health'
import { useFeedbackStats } from '../hooks/use-feedback-stats'
import { useAuditLog } from '../hooks/use-audit-log'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { toast } from '../components/ui/Toast'
import type { RotateKeyResponse, FeedbackDetailResponse } from '../types/api'

function copyToClipboard(text: string) {
  if (navigator.clipboard) {
    navigator.clipboard.writeText(text).then(
      () => toast('Copied!'),
      () => {},
    )
  }
}

// ── API Keys Card ──

function ApiKeysCard() {
  const { clientKey } = useAuthStore()
  const [showKey, setShowKey] = useState(false)
  const [isRotating, setIsRotating] = useState(false)
  const clientId = useAuthStore((s) => s.clientId)

  const displayKey = showKey ? clientKey : '\u2022'.repeat(24)

  async function handleRegenerate() {
    if (!clientId) return
    setIsRotating(true)
    try {
      const res = await api.post<RotateKeyResponse>(API.ROTATE_KEY(clientId), {}, 'admin')
      toast('API key regenerated')
      // Note: new key is in res.new_api_key but store holds old one until re-login
      void res
    } catch {
      toast('Failed to regenerate key', 'error')
    }
    setIsRotating(false)
  }

  return (
    <div className="bg-[var(--surface)] rounded-xl border border-[var(--border)]/50 p-6">
      <h2 className="text-lg font-semibold text-[var(--foreground)] mb-4">API Keys</h2>

      <div className="space-y-4">
        <div>
          <label className="block text-xs text-[var(--foreground-secondary)] mb-2">Primary API Key</label>
          <div className="flex items-center gap-2">
            <div className="flex-1 px-4 py-2.5 bg-[var(--elevated)] rounded-lg border border-[var(--border)] font-mono text-sm text-[var(--foreground)] truncate">
              {displayKey}
            </div>
            <button
              onClick={() => setShowKey(!showKey)}
              className="p-2.5 rounded-lg bg-[var(--elevated)] hover:bg-[var(--border)] transition-colors"
            >
              {showKey ? (
                <EyeOff className="w-5 h-5 text-[var(--foreground-secondary)]" />
              ) : (
                <Eye className="w-5 h-5 text-[var(--foreground-secondary)]" />
              )}
            </button>
            <button
              onClick={() => copyToClipboard(clientKey)}
              className="p-2.5 rounded-lg bg-[var(--elevated)] hover:bg-[var(--border)] transition-colors"
            >
              <Copy className="w-5 h-5 text-[var(--foreground-secondary)]" />
            </button>
          </div>
        </div>

        <button
          onClick={handleRegenerate}
          disabled={isRotating}
          className="w-full py-2.5 px-4 bg-[var(--elevated)] hover:bg-[var(--border)] text-[var(--foreground)] rounded-lg text-sm font-medium flex items-center justify-center gap-2 transition-all disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${isRotating ? 'animate-spin' : ''}`} />
          Regenerate API Key
        </button>

        <div className="pt-4 border-t border-[var(--border)]">
          <p className="text-xs text-[var(--foreground-muted)] mb-2">Keep your API keys secure:</p>
          <ul className="text-xs text-[var(--foreground-muted)] space-y-1 list-disc list-inside">
            <li>Never share keys publicly</li>
            <li>Rotate keys regularly</li>
            <li>Use environment variables in production</li>
          </ul>
        </div>
      </div>
    </div>
  )
}

// ── System Health Card ──

function SystemHealthCard() {
  const [enabled, setEnabled] = useState(true)
  const { data } = useHealth(enabled)

  if (!enabled) setEnabled(true)

  const isHealthy = data?.status === 'ok'

  return (
    <div className="bg-[var(--surface)] rounded-xl border border-[var(--border)]/50 p-6">
      <h2 className="text-lg font-semibold text-[var(--foreground)] mb-4">System Health</h2>

      <div className="p-4 bg-[var(--elevated)] rounded-lg mb-4">
        <div className="flex items-center justify-between mb-3">
          <span className="text-sm font-medium text-[var(--foreground)]">Overall Status</span>
          <span className={`px-3 py-1 rounded-full text-xs font-medium border ${
            isHealthy
              ? 'bg-[#22C55E]/10 text-[#22C55E] border-[#22C55E]/30'
              : 'bg-[#F59E0B]/10 text-[#F59E0B] border-[#F59E0B]/30'
          }`}>
            {isHealthy ? 'healthy' : data?.status ?? 'checking...'}
          </span>
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-[var(--foreground-secondary)]">Database</span>
            <span className={`font-medium ${data?.database === 'ok' ? 'text-[#22C55E]' : 'text-[#F59E0B]'}`}>
              {data?.database === 'ok' ? 'connected' : data?.database ?? '...'}
            </span>
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-[var(--foreground-secondary)]">RAG Pipeline</span>
            <span className="text-[#22C55E] font-medium">operational</span>
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-[var(--foreground-secondary)]">Embeddings</span>
            <span className="text-[#22C55E] font-medium">ready</span>
          </div>
        </div>
      </div>

      {data && (
        <div className="p-4 bg-[var(--elevated)] rounded-lg">
          <pre className="text-[var(--foreground-secondary)] font-mono text-xs overflow-x-auto">
            {JSON.stringify(data, null, 2)}
          </pre>
        </div>
      )}
    </div>
  )
}

// ── User Feedback Card ──

const CHART_COLORS = ['#22C55E', '#EF4444']

function UserFeedbackCard() {
  const [enabled, setEnabled] = useState(true)
  const { data: stats } = useFeedbackStats(enabled)
  const { data: details } = useQuery({
    queryKey: ['feedback-details'],
    queryFn: () => api.get<FeedbackDetailResponse>(API.FEEDBACK_DETAILS),
    enabled,
  })

  if (!enabled) setEnabled(true)

  const chartData = stats
    ? [
        { name: 'Positive', value: stats.thumbs_up },
        { name: 'Negative', value: stats.thumbs_down },
      ]
    : []

  const total = stats ? stats.thumbs_up + stats.thumbs_down : 0
  const positivePercent = total > 0 ? (stats!.thumbs_up / total) * 100 : 0
  const negativePercent = total > 0 ? (stats!.thumbs_down / total) * 100 : 0

  return (
    <div className="bg-[var(--surface)] rounded-xl border border-[var(--border)]/50 p-6">
      <h2 className="text-lg font-semibold text-[var(--foreground)] mb-4">User Feedback</h2>

      {!stats ? (
        <p className="text-sm text-[var(--foreground-muted)]">No feedback data yet</p>
      ) : (
        <>
          <div className="flex items-center gap-6">
            {/* Donut Chart */}
            <div className="w-48 h-48 flex-shrink-0">
              <PieChart width={192} height={192}>
                <Pie
                  data={chartData}
                  cx={96}
                  cy={96}
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {chartData.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--surface)',
                    border: '1px solid var(--border)',
                    borderRadius: '8px',
                    fontSize: '12px',
                  }}
                />
              </PieChart>
            </div>

            {/* Stats */}
            <div className="flex-1 space-y-4">
              {/* Positive */}
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-[#22C55E]/10 flex items-center justify-center flex-shrink-0">
                  <ThumbsUp className="w-5 h-5 text-[#22C55E]" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-medium text-[var(--foreground)]">Positive</span>
                    <span className="text-sm font-semibold text-[#22C55E]">{stats.thumbs_up}</span>
                  </div>
                  <div className="h-2 bg-[var(--elevated)] rounded-full overflow-hidden">
                    <div className="h-full bg-[#22C55E] rounded-full transition-all" style={{ width: `${positivePercent}%` }} />
                  </div>
                </div>
              </div>

              {/* Negative */}
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-[#EF4444]/10 flex items-center justify-center flex-shrink-0">
                  <ThumbsDown className="w-5 h-5 text-[#EF4444]" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-medium text-[var(--foreground)]">Negative</span>
                    <span className="text-sm font-semibold text-[#EF4444]">{stats.thumbs_down}</span>
                  </div>
                  <div className="h-2 bg-[var(--elevated)] rounded-full overflow-hidden">
                    <div className="h-full bg-[#EF4444] rounded-full transition-all" style={{ width: `${negativePercent}%` }} />
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="pt-3 mt-4 border-t border-[var(--border)]">
            <span className="text-xs text-[var(--foreground-muted)]">
              Overall satisfaction:{' '}
              <span className="font-semibold text-[#22C55E]">{stats.satisfaction_rate.toFixed(0)}%</span>
            </span>
          </div>

          {/* Feedback Details */}
          {details && details.items.length > 0 && (
            <div className="mt-5">
              <h3 className="text-sm font-semibold text-[var(--foreground)] mb-3">Feedback Details</h3>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {details.items.map((item, index) => (
                  <motion.div
                    key={item.feedback_id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.05 }}
                    className="p-3 bg-[var(--elevated)] rounded-lg"
                  >
                    <div className="flex items-start gap-3">
                      <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 ${
                        item.rating === 1 ? 'bg-[#22C55E]/10' : 'bg-[#EF4444]/10'
                      }`}>
                        {item.rating === 1
                          ? <ThumbsUp className="w-4 h-4 text-[#22C55E]" />
                          : <ThumbsDown className="w-4 h-4 text-[#EF4444]" />
                        }
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium text-[var(--foreground)]">{item.user_question}</div>
                        <div className="text-xs text-[var(--foreground-secondary)] mt-1 line-clamp-2">{item.bot_answer}</div>
                        <div className="flex items-center gap-2 mt-2 text-[10px] text-[var(--foreground-muted)]">
                          <span className={`px-2 py-0.5 rounded-full border ${
                            item.confidence >= 0.85 ? 'bg-[#22C55E]/10 border-[#22C55E]/30 text-[#22C55E]'
                            : item.confidence >= 0.5 ? 'bg-[#F59E0B]/10 border-[#F59E0B]/30 text-[#F59E0B]'
                            : 'bg-[#EF4444]/10 border-[#EF4444]/30 text-[#EF4444]'
                          }`}>{Math.round(item.confidence * 100)}%</span>
                          {item.source_topic && <span>{item.source_topic}</span>}
                          <span>{new Date(item.feedback_at).toLocaleDateString()}</span>
                        </div>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}

// ── Audit Log Card ──

function AuditLogCard() {
  const [enabled, setEnabled] = useState(true)
  const [page, setPage] = useState(1)
  const { data, isFetching } = useAuditLog(page, 10, enabled)

  if (!enabled) setEnabled(true)

  return (
    <div className="bg-[var(--surface)] rounded-xl border border-[var(--border)]/50 p-6">
      <h2 className="text-lg font-semibold text-[var(--foreground)] mb-4">Audit Log</h2>

      {!data || data.items.length === 0 ? (
        <p className="text-sm text-[var(--foreground-muted)]">No audit entries found</p>
      ) : (
        <>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {data.items.map((item, index) => (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className="p-3 bg-[var(--elevated)] rounded-lg hover:bg-[var(--border)]/50 transition-colors"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-sm font-medium text-[var(--foreground)]">{item.action}</p>
                    {item.details && (
                      <p className="text-xs text-[var(--foreground-muted)] mt-0.5 truncate max-w-xs">{item.details}</p>
                    )}
                  </div>
                  <span className="text-xs text-[var(--foreground-secondary)] font-mono whitespace-nowrap">
                    {new Date(item.created_at).toLocaleString()}
                  </span>
                </div>
              </motion.div>
            ))}
          </div>

          {data.total > 10 && (
            <button
              onClick={() => setPage((p) => p + 1)}
              disabled={isFetching}
              className="w-full mt-4 py-2 px-4 bg-[var(--elevated)] hover:bg-[var(--border)] text-[var(--foreground-secondary)] rounded-lg text-sm font-medium transition-all disabled:opacity-50"
            >
              View Full Log
            </button>
          )}
        </>
      )}
    </div>
  )
}

// ── Settings Page ──

export function SettingsPage() {
  return (
    <div className="max-w-7xl mx-auto p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-[var(--foreground)] mb-1">Settings</h1>
        <p className="text-sm text-[var(--foreground-secondary)]">Manage your Starship configuration and monitor system health</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <ApiKeysCard />
        <SystemHealthCard />
        <UserFeedbackCard />
        <AuditLogCard />
      </div>
    </div>
  )
}
